"""
Comprehensive tests for TaskPay integration
"""
import pytest
import asyncio
from agents.taskpay_worker import TaskPayWorker, WorkerPool, RateLimiter, CircuitBreaker
from monitoring.taskpay_guardian import TaskPayGuardian
from analytics.taskpay_analytics import TaskPayAnalytics


class TestRateLimiter:
    """Test rate limiter functionality"""
    
    @pytest.mark.asyncio
    async def test_rate_limit_basic(self):
        limiter = RateLimiter(max_requests=3, time_window=1)
        
        # Should allow 3 requests
        for _ in range(3):
            result = await limiter.acquire()
            assert result == True
    
    @pytest.mark.asyncio
    async def test_rate_limit_wait(self):
        limiter = RateLimiter(max_requests=2, time_window=1)
        
        # First 2 should be instant
        await limiter.acquire()
        await limiter.acquire()
        
        # 3rd should wait
        import time
        start = time.time()
        await limiter.acquire()
        elapsed = time.time() - start
        assert elapsed >= 0.9


class TestCircuitBreaker:
    """Test circuit breaker functionality"""
    
    def test_circuit_breaker_opens(self):
        breaker = CircuitBreaker(max_failures=3, reset_timeout=1)
        
        # Should allow calls initially
        breaker.call()
        
        # After 3 failures, should open
        breaker.failure()
        breaker.failure()
        breaker.failure()
        
        assert breaker.is_open == True
        
        # Should raise exception when open
        with pytest.raises(Exception):
            breaker.call()
    
    def test_circuit_breaker_reset(self):
        breaker = CircuitBreaker(max_failures=2, reset_timeout=1)
        
        # Trigger open
        breaker.failure()
        breaker.failure()
        assert breaker.is_open == True
        
        # Success should reset
        import time
        time.sleep(1.1)
        breaker.success()
        assert breaker.is_open == False


class TestTaskPayWorker:
    """Test TaskPay worker"""
    
    @pytest.mark.asyncio
    async def test_worker_initialization(self):
        worker = TaskPayWorker(
            worker_id="test_worker_1",
            account_config={"email": "test@test.com", "password": "test"},
            demo_mode=True
        )
        
        assert worker.worker_id == "test_worker_1"
        assert worker.demo_mode == True
        assert worker.tasks_completed == 0
        assert worker.earnings == 0.0
    
    @pytest.mark.asyncio
    async def test_worker_execute_task_demo(self):
        worker = TaskPayWorker(
            worker_id="test_worker_1",
            account_config={},
            demo_mode=True
        )
        
        # Execute demo task
        result = await worker._execute_task("demo_task_001")
        
        # Should return bool
        assert isinstance(result, bool)


class TestTaskPayGuardian:
    """Test monitoring and ban detection"""
    
    @pytest.mark.asyncio
    async def test_guardian_initialization(self):
        guardian = TaskPayGuardian()
        
        assert guardian.is_watching == False
        assert len(guardian.alerts) == 0
    
    @pytest.mark.asyncio
    async def test_ban_detection_consecutive_failures(self):
        guardian = TaskPayGuardian()
        
        # Update stats with high failures
        stats = {
            "consecutive_failures": 6,
            "total_tasks": 10,
            "successful_tasks": 4
        }
        
        guardian.update_account_stats("test_account", stats)
        
        # Should trigger alert
        await guardian._check_account("test_account", stats)
        
        # Check alert was created
        assert len(guardian.alerts) > 0
        assert guardian.alerts[-1]["severity"] == "CRITICAL"


class TestTaskPayAnalytics:
    """Test analytics and metrics"""
    
    def test_analytics_initialization(self, tmp_path):
        analytics = TaskPayAnalytics(data_dir=str(tmp_path))
        
        assert analytics.metrics["total_earnings"] == 0.0
        assert analytics.metrics["total_tasks_completed"] == 0
    
    def test_record_task_completion(self, tmp_path):
        analytics = TaskPayAnalytics(data_dir=str(tmp_path))
        
        analytics.record_task_completion(
            account_id="test_account",
            task_id="task_001",
            earned=150.50,
            duration=30
        )
        
        assert analytics.metrics["total_earnings"] == 150.50
        assert analytics.metrics["total_tasks_completed"] == 1
        assert "test_account" in analytics.metrics["accounts"]
    
    def test_success_rate_calculation(self, tmp_path):
        analytics = TaskPayAnalytics(data_dir=str(tmp_path))
        
        # Add some completions and failures
        analytics.metrics["total_tasks_completed"] = 8
        analytics.metrics["total_tasks_failed"] = 2
        
        success_rate = analytics._calculate_success_rate()
        assert success_rate == 80.0


@pytest.mark.asyncio
async def test_integration_worker_pool():
    """Test worker pool with multiple workers"""
    accounts = [
        {"email": "test1@test.com", "password": "pass1"},
        {"email": "test2@test.com", "password": "pass2"},
    ]
    
    pool = WorkerPool(accounts=accounts, demo_mode=True)
    
    # Check stats before start
    stats = pool.get_stats()
    assert stats["total_workers"] == 0
    assert stats["total_earnings"] == 0.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
