import random
import asyncio
import logging
from typing import Dict, List
from datetime import datetime, time as dt_time
import json

logger = logging.getLogger(__name__)

class HumanEmulator:
    """Эмуляция поведения человека"""
    
    def __init__(self, profile: str = "casual"):
        self.profile = self._load_profile(profile)
        self.last_action_time = datetime.now()
    
    def _load_profile(self, profile_name: str) -> Dict:
        """Загрузка профиля пользователя"""
        try:
            with open("config/human_profiles.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                profiles = data.get("profiles", {})
                
                if profile_name in profiles:
                    return profiles[profile_name]
                elif "casual" in profiles:
                    logger.warning(f"Profile '{profile_name}' not found, using 'casual'")
                    return profiles["casual"]
                else:
                    logger.warning("No profiles found in config, using defaults")
                    return self._get_default_profile()
        except FileNotFoundError:
            logger.warning("Human profiles config not found, using defaults")
            return self._get_default_profile()
        except Exception as e:
            logger.error(f"Error loading profile: {e}, using defaults")
            return self._get_default_profile()
    
    def _get_default_profile(self) -> Dict:
        """Профиль по умолчанию"""
        return {
            "name": "casual",
            "typing_wpm": 35,
            "reading_speed_wpm": 200,
            "error_rate": 0.06,
            "pause_probability": 0.3,
            "activity_hours": {"start": 9, "end": 23},
            "break_probability": 0.15,
            "break_duration_min": 5,
            "break_duration_max": 15
        }
    
    async def human_delay(self, min_ms: int = None, max_ms: int = None):
        """Человеческая задержка с учетом профиля"""
        if min_ms is None:
            min_ms = 1000
        if max_ms is None:
            max_ms = 4000
        
        delay = random.randint(min_ms, max_ms) / 1000.0
        
        if random.random() < self.profile.get("pause_probability", 0.3):
            delay *= random.uniform(1.5, 3.0)
        
        logger.debug(f"⏳ Human delay: {delay:.2f}s")
        await asyncio.sleep(delay)
        
        self.last_action_time = datetime.now()
    
    async def reading_delay(self, text: str):
        """Задержка на чтение текста"""
        wpm = self.profile.get("reading_speed_wpm", 200)
        words = len(text.split())
        delay_seconds = (words / wpm) * 60
        
        delay_seconds *= random.uniform(0.8, 1.2)
        
        logger.debug(f"📖 Reading delay: {delay_seconds:.2f}s for {words} words")
        await asyncio.sleep(delay_seconds)
    
    async def thinking_pause(self, min_seconds: int = 2, max_seconds: int = 8):
        """Пауза на размышление"""
        delay = random.randint(min_seconds, max_seconds)
        logger.debug(f"🤔 Thinking pause: {delay}s")
        await asyncio.sleep(delay)
    
    def should_take_break(self) -> bool:
        """Проверка, нужен ли перерыв"""
        time_since_last = (datetime.now() - self.last_action_time).seconds
        
        if time_since_last < 300:
            return False
        
        return random.random() < self.profile.get("break_probability", 0.15)
    
    async def take_break(self):
        """Взять перерыв"""
        duration = random.randint(
            self.profile.get("break_duration_min", 5),
            self.profile.get("break_duration_max", 15)
        ) * 60
        
        logger.info(f"☕ Taking break: {duration // 60} minutes")
        await asyncio.sleep(duration)
    
    def is_active_hours(self) -> bool:
        """Проверка, рабочее ли время"""
        current_hour = datetime.now().hour
        start = self.profile.get("activity_hours", {}).get("start", 9)
        end = self.profile.get("activity_hours", {}).get("end", 23)
        
        return start <= current_hour < end
    
    async def wait_until_active_hours(self):
        """Ожидание рабочих часов"""
        while not self.is_active_hours():
            logger.info("😴 Outside activity hours, sleeping for 1 hour")
            await asyncio.sleep(3600)
    
    def get_typing_wpm(self) -> int:
        """Получить скорость печати с вариацией"""
        base_wpm = self.profile.get("typing_wpm", 35)
        return int(base_wpm * random.uniform(0.8, 1.2))
    
    def get_error_rate(self) -> float:
        """Получить процент ошибок"""
        return self.profile.get("error_rate", 0.06)
    
    async def random_mouse_movement(self, page):
        """Случайное движение мышкой"""
        try:
            viewport = page.viewport_size
            x = random.randint(0, viewport["width"])
            y = random.randint(0, viewport["height"])
            
            await page.mouse.move(x, y)
            logger.debug(f"🖱️ Mouse moved to ({x}, {y})")
        except Exception as e:
            logger.error(f"Mouse movement error: {e}")
    
    async def random_scroll(self, page):
        """Случайная прокрутка"""
        try:
            scroll_amount = random.randint(100, 500)
            await page.mouse.wheel(0, scroll_amount)
            logger.debug(f"📜 Scrolled {scroll_amount}px")
            await self.human_delay(500, 1500)
        except Exception as e:
            logger.error(f"Scroll error: {e}")
