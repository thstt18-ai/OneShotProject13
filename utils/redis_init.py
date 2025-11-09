
import logging
import os

logger = logging.getLogger(__name__)

def check_redis_availability() -> bool:
    """Проверка доступности Redis"""
    try:
        import redis.asyncio as redis
        
        redis_url = os.getenv("REDIS_URL")
        if not redis_url:
            logger.info("ℹ️ Redis URL не настроен, используется fallback storage")
            return False
        
        # Простая проверка подключения
        client = redis.Redis.from_url(redis_url, decode_responses=True, socket_connect_timeout=2)
        client.ping()
        client.close()
        logger.info("✅ Redis доступен")
        return True
    except Exception as e:
        logger.info(f"ℹ️ Redis недоступен, используется fallback storage: {e}")
        return False

def get_storage_info() -> dict:
    """Получить информацию о хранилище"""
    is_redis = check_redis_availability()
    
    return {
        "type": "redis" if is_redis else "fallback",
        "redis_available": is_redis,
        "fallback_enabled": True
    }
