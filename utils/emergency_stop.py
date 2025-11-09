import asyncio
import logging
from utils.redis_queue import RedisQueue

logger = logging.getLogger(__name__)

async def trigger_emergency_stop() -> bool:
    """Глобальная аварийная остановка всех воркеров"""
    try:
        queue = RedisQueue()
        
        await queue.set("emergency:stop:global", "true", ttl=3600)
        logger.critical("🚨 EMERGENCY STOP ACTIVATED")
        
        worker_keys = await queue.keys("worker_*:active")
        for worker_key in worker_keys:
            try:
                worker_id = worker_key.split(":")[0]
                await queue.set(f"{worker_id}:should_stop", "true", ttl=3600)
                logger.info(f"🛑 Stop signal sent to {worker_id}")
            except Exception as e:
                logger.error(f"Failed to stop worker {worker_key}: {e}")
        
        await queue.set("taskpay:ban:detected", "true", ttl=86400)
        
        logger.info(f"✅ Emergency stop completed: {len(worker_keys)} workers stopped")
        return True
        
    except Exception as e:
        logger.error(f"Emergency stop error: {e}")
        return False

async def check_emergency_stop() -> bool:
    """Проверка флага аварийной остановки"""
    try:
        queue = RedisQueue()
        stop_flag = await queue.get("emergency:stop:global")
        return stop_flag == "true"
    except Exception as e:
        logger.error(f"Check emergency stop error: {e}")
        return False

async def clear_emergency_stop() -> bool:
    """Снятие аварийной остановки"""
    try:
        queue = RedisQueue()
        
        await queue.delete("emergency:stop:global")
        
        worker_keys = await queue.keys("worker_*:should_stop")
        for worker_key in worker_keys:
            await queue.delete(worker_key)
        
        await queue.delete("taskpay:ban:detected")
        
        logger.info("✅ Emergency stop cleared")
        return True
        
    except Exception as e:
        logger.error(f"Clear emergency stop error: {e}")
        return False
