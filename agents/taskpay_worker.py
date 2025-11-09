"""
TaskPay Worker - Autonomous task execution with Redis queue
"""
import asyncio
import logging
import random
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import json

from core.shared_state import get_shared_state

logger = logging.getLogger(__name__)
shared_state = get_shared_state()


class CircuitBreaker:
    """Circuit breaker for fault tolerance"""
    def __init__(self, max_failures=3, reset_timeout=60):
        self.max_failures = max_failures
        self.reset_timeout = reset_timeout
        self.failures = 0
        self.last_failure_time = None
        self.is_open = False
    
    def call(self):
        if self.is_open:
            if datetime.now() - self.last_failure_time > timedelta(seconds=self.reset_timeout):
                logger.info("🔄 Circuit breaker resetting...")
                self.failures = 0
                self.is_open = False
            else:
                raise Exception("Circuit breaker is OPEN - too many failures")
    
    def success(self):
        self.failures = 0
        self.is_open = False
    
    def failure(self):
        self.failures += 1
        self.last_failure_time = datetime.now()
        if self.failures >= self.max_failures:
            self.is_open = True
            logger.error(f"❌ Circuit breaker OPENED after {self.failures} failures")


class RateLimiter:
    """Rate limiter - strict 30 requests/minute"""
    def __init__(self, max_requests=30, time_window=60):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = []
    
    async def acquire(self):
        now = datetime.now()
        
        # Remove old requests
        self.requests = [req for req in self.requests if now - req < timedelta(seconds=self.time_window)]
        
        if len(self.requests) >= self.max_requests:
            wait_time = (self.requests[0] + timedelta(seconds=self.time_window) - now).total_seconds()
            logger.warning(f"⏳ Rate limit reached, waiting {wait_time:.1f}s")
            await asyncio.sleep(wait_time + 1)
            self.requests = []
        
        self.requests.append(now)
        return True


class TaskPayWorker:
    """Autonomous worker for TaskPay"""
    
    def __init__(self, worker_id: str, account_config: Dict[str, Any], demo_mode: bool = True):
        self.worker_id = worker_id
        self.account_config = account_config
        self.demo_mode = demo_mode
        self.is_running = False
        self.tasks_completed = 0
        self.earnings = 0.0
        
        self.rate_limiter = RateLimiter()
        self.circuit_breaker = CircuitBreaker()
        
        logger.info(f"✅ Worker {worker_id} initialized (demo={demo_mode})")
    
    async def start(self):
        """Start worker loop"""
        self.is_running = True
        logger.info(f"🚀 Worker {self.worker_id} starting...")
        
        while self.is_running:
            try:
                self.circuit_breaker.call()
                await self.rate_limiter.acquire()
                
                # Execute task
                task_id = f"demo_task_{random.randint(1000, 9999)}"
                success = await self._execute_task(task_id)
                
                if success:
                    self.circuit_breaker.success()
                    self.tasks_completed += 1
                    earned = random.uniform(50, 500)
                    self.earnings += earned
                    logger.info(f"✅ Worker {self.worker_id}: Task {task_id} completed, earned {earned:.2f}₽")
                    
                    # Update shared state
                    await shared_state.increment("balance", earned)
                    await shared_state.increment("tasks_completed", 1)
                else:
                    self.circuit_breaker.failure()
                    logger.warning(f"⚠️ Worker {self.worker_id}: Task {task_id} failed")
                
                # Human-like delay
                await asyncio.sleep(random.uniform(300, 600))
                
            except Exception as e:
                logger.error(f"❌ Worker {self.worker_id} error: {e}")
                await asyncio.sleep(60)
    
    async def _execute_task(self, task_id: str) -> bool:
        """Execute a single task"""
        if self.demo_mode:
            await asyncio.sleep(random.uniform(1, 3))
            return random.random() > 0.1
        
        # Real execution would use TaskPayRealClient here
        return False
    
    async def stop(self):
        """Stop worker gracefully"""
        self.is_running = False
        logger.info(f"⏹️ Worker {self.worker_id} stopped. Completed: {self.tasks_completed}, Earned: {self.earnings:.2f}₽")


class WorkerPool:
    """Pool of TaskPay workers"""
    
    def __init__(self, accounts: list, demo_mode: bool = True):
        self.accounts = accounts
        self.demo_mode = demo_mode
        self.workers = []
    
    async def start_all(self):
        """Start all workers"""
        logger.info(f"🚀 Starting worker pool with {len(self.accounts)} workers...")
        
        for i, account in enumerate(self.accounts):
            worker = TaskPayWorker(
                worker_id=f"worker_{i+1}",
                account_config=account,
                demo_mode=self.demo_mode
            )
            self.workers.append(worker)
            
            # Start worker in background
            asyncio.create_task(worker.start())
            
            # Stagger worker starts
            await asyncio.sleep(random.uniform(5, 15))
        
        # Update shared state
        await shared_state.set("active_workers", len(self.workers))
        
        logger.info(f"✅ All {len(self.workers)} workers started")
    
    async def stop_all(self):
        """Stop all workers"""
        logger.info("⏹️ Stopping all workers...")
        for worker in self.workers:
            await worker.stop()
        logger.info("✅ All workers stopped")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get pool statistics"""
        total_tasks = sum(w.tasks_completed for w in self.workers)
        total_earnings = sum(w.earnings for w in self.workers)
        
        return {
            "total_workers": len(self.workers),
            "active_workers": sum(1 for w in self.workers if w.is_running),
            "total_tasks_completed": total_tasks,
            "total_earnings": round(total_earnings, 2),
            "average_earnings_per_worker": round(total_earnings / len(self.workers), 2) if self.workers else 0
        }
