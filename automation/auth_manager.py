import asyncio
import logging
from typing import Dict, Optional
from datetime import datetime, timedelta
import json
from utils.redis_queue import RedisQueue

logger = logging.getLogger(__name__)

class AuthManager:
    """Управление логином/паролем и сессиями"""
    
    def __init__(self):
        self.queue = RedisQueue()
        self.session_ttl = 86400
    
    async def save_session(self, email: str, cookies: list, metadata: Optional[Dict] = None):
        """Сохранение сессии в Redis"""
        session_data = {
            "cookies": cookies,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        await self.queue.set(
            f"session:{email}",
            json.dumps(session_data),
            ttl=self.session_ttl
        )
        
        logger.info(f"✅ Session saved for {email}")
    
    async def load_session(self, email: str) -> Optional[Dict]:
        """Загрузка сессии из Redis"""
        session_raw = await self.queue.get(f"session:{email}")
        
        if not session_raw:
            logger.warning(f"No session found for {email}")
            return None
        
        try:
            session_data = json.loads(session_raw)
            
            timestamp = datetime.fromisoformat(session_data["timestamp"])
            if datetime.now() - timestamp > timedelta(hours=23):
                logger.warning(f"Session expired for {email}")
                return None
            
            logger.info(f"✅ Session loaded for {email}")
            return session_data
            
        except Exception as e:
            logger.error(f"Failed to load session for {email}: {e}")
            return None
    
    async def is_session_valid(self, email: str) -> bool:
        """Проверка валидности сессии"""
        session = await self.load_session(email)
        return session is not None
    
    async def clear_session(self, email: str):
        """Удаление сессии"""
        await self.queue.delete(f"session:{email}")
        logger.info(f"🗑️ Session cleared for {email}")
    
    async def get_active_sessions(self) -> list:
        """Получение всех активных сессий"""
        pattern = "session:*"
        sessions = []
        
        keys = await self.queue.keys(pattern)
        for key in keys:
            email = key.replace("session:", "")
            if await self.is_session_valid(email):
                sessions.append(email)
        
        return sessions
