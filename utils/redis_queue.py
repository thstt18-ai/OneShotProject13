import asyncio
import logging
from typing import Optional, List
import os

logger = logging.getLogger(__name__)

try:
    import redis.asyncio as redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("redis.asyncio not available, using fallback")

def get_redis_url() -> str:
    """Авто-определение Redis URL для Replit/Production"""
    # 1. Проверяем переменную окружения
    if os.getenv("REDIS_URL"):
        return os.getenv("REDIS_URL")
    
    # 2. Для Replit - не используем Redis, только fallback
    if os.getenv("REPLIT_DB_URL"):
        return None  # Replit не поддерживает Redis по умолчанию
    
    # 3. Для локальной разработки
    return "redis://localhost:6379"

class RedisQueue:
    """Очередь задач и метрики с Redis"""
    
    def __init__(self):
        self.redis_url = get_redis_url()
        self._client = None
        self._fallback_storage = {}
        self._fallback_lists = {}
    
    async def _get_client(self):
        """Получение Redis клиента"""
        if not REDIS_AVAILABLE or self.redis_url is None:
            if not hasattr(self, '_logged_no_redis'):
                logger.info("ℹ️ Redis not configured, using fallback storage")
                self._logged_no_redis = True
            return None
        
        if self._client is None:
            try:
                self._client = redis.Redis.from_url(
                    self.redis_url,
                    decode_responses=True,
                    socket_connect_timeout=5
                )
                await self._client.ping()
                if not hasattr(self, '_logged_redis_success'):
                    logger.info("✅ Redis connected")
                    self._logged_redis_success = True
            except Exception as e:
                if not hasattr(self, '_logged_redis_error'):
                    logger.warning(f"⚠️ Redis unavailable, using fallback storage")
                    self._logged_redis_error = True
                self._client = None
        
        return self._client
    
    async def set(self, key: str, value: str, ttl: Optional[int] = None):
        """Установка значения"""
        client = await self._get_client()
        
        if client:
            try:
                if ttl:
                    await client.setex(key, ttl, value)
                else:
                    await client.set(key, value)
                return True
            except Exception:
                pass  # Fallback to local storage
        
        self._fallback_storage[key] = value
        return True
    
    async def get(self, key: str) -> Optional[str]:
        """Получение значения"""
        client = await self._get_client()
        
        if client:
            try:
                value = await client.get(key)
                return value
            except Exception:
                pass  # Fallback to local storage
        
        return self._fallback_storage.get(key)
    
    async def delete(self, key: str):
        """Удаление значения"""
        client = await self._get_client()
        
        if client:
            try:
                await client.delete(key)
                return True
            except Exception:
                pass
        
        if key in self._fallback_storage:
            del self._fallback_storage[key]
        return True
    
    async def incr(self, key: str, amount: int = 1) -> int:
        """Увеличение счетчика"""
        client = await self._get_client()
        
        if client:
            try:
                return await client.incrby(key, amount)
            except Exception:
                pass
        
        current = int(self._fallback_storage.get(key, 0))
        new_value = current + amount
        self._fallback_storage[key] = str(new_value)
        return new_value
    
    async def keys(self, pattern: str) -> List[str]:
        """Поиск ключей по паттерну"""
        client = await self._get_client()
        
        if client:
            try:
                keys = await client.keys(pattern)
                return [k.decode() if isinstance(k, bytes) else k for k in keys]
            except Exception:
                pass
        
        import fnmatch
        return [k for k in self._fallback_storage.keys() if fnmatch.fnmatch(k, pattern)]
    
    async def lrange(self, key: str, start: int, end: int) -> List[str]:
        """Получение элементов списка"""
        client = await self._get_client()
        
        if client:
            try:
                return await client.lrange(key, start, end)
            except Exception:
                pass
        
        value = self._fallback_lists.get(key, [])
        if end == -1:
            return value[start:]
        return value[start:end+1]
    
    async def lpush(self, key: str, value: str):
        """Добавление в начало списка"""
        client = await self._get_client()
        
        if client:
            try:
                return await client.lpush(key, value)
            except Exception:
                pass
        
        if key not in self._fallback_lists:
            self._fallback_lists[key] = []
        
        self._fallback_lists[key].insert(0, value)
        return True
    
    async def set_metric(self, key: str, value: str, ttl: Optional[int] = None):
        """Установка метрики (алиас для set)"""
        return await self.set(f"metric:{key}", value, ttl)
    
    async def get_metric(self, key: str) -> Optional[str]:
        """Получение метрики (алиас для get)"""
        return await self.get(f"metric:{key}")
    
    async def increment_metric(self, key: str, amount: float = 1.0):
        """Увеличение метрики"""
        client = await self._get_client()
        
        if client:
            try:
                return await client.incrbyfloat(f"metric:{key}", amount)
            except Exception:
                pass
        
        current = float(self._fallback_storage.get(f"metric:{key}", 0))
        new_value = current + amount
        self._fallback_storage[f"metric:{key}"] = str(new_value)
        return new_value
    
    async def log(self, level: str, message: str, source: str = "system"):
        """Логирование события в Redis"""
        from datetime import datetime
        import json
        
        try:
            log_entry = json.dumps({
                "timestamp": datetime.now().isoformat(),
                "level": level.upper(),
                "message": message,
                "source": source
            })
            
            await self.lpush("logs:stream", log_entry)
            
            client = await self._get_client()
            if client:
                try:
                    await client.publish("logs:stream", log_entry)
                except Exception:
                    pass  # Silent fail
            
            logger.info(f"[{level.upper()}] [{source}] {message}")
        except Exception as e:
            logger.error(f"Failed to log message: {e}")
    
    async def llen(self, key: str) -> int:
        """Получение длины списка"""
        client = await self._get_client()
        
        if client:
            try:
                return await client.llen(key)
            except Exception:
                pass
        
        value = self._fallback_lists.get(key, [])
        return len(value)
    
    async def exists(self, key: str) -> bool:
        """Проверка существования ключа"""
        client = await self._get_client()
        
        if client:
            try:
                return await client.exists(key) > 0
            except Exception:
                pass
        
        return key in self._fallback_storage
    
    async def close(self):
        """Закрытие соединения"""
        if self._client:
            try:
                await self._client.close()
            except Exception as e:
                logger.warning(f"Error closing Redis connection: {e}")
            finally:
                self._client = None
    
    async def __aenter__(self):
        """Async context manager entry"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()
