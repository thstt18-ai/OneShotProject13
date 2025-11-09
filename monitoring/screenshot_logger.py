import asyncio
import logging
from typing import Dict
from datetime import datetime
from automation.stealth_browser import TaskPayStealthBrowser

logger = logging.getLogger(__name__)

class ScreenshotLogger:
    """Скриншоты каждые 5 минут для мониторинга"""
    
    def __init__(self, account: Dict[str, str]):
        self.account = account
        self.interval_seconds = 300
    
    async def start_logging(self):
        """Запуск логирования скриншотов"""
        logger.info(f"📸 Starting screenshot logger for {self.account['email']}")
        
        while True:
            try:
                await self._capture_screenshot()
                await asyncio.sleep(self.interval_seconds)
            except Exception as e:
                logger.error(f"Screenshot error: {e}")
                await asyncio.sleep(60)
    
    async def _capture_screenshot(self):
        """Создание скриншота текущего состояния"""
        try:
            async with TaskPayStealthBrowser(self.account) as browser:
                if not await browser.login():
                    logger.warning("Cannot capture screenshot: not logged in")
                    return
                
                await browser.page.goto("https://taskpay.ru/dashboard", wait_until="networkidle", timeout=15000)
                
                timestamp = int(datetime.now().timestamp())
                email_safe = self.account['email'].replace('@', '_').replace('.', '_')
                filename = f"screenshots/{email_safe}_{timestamp}.png"
                
                await browser.page.screenshot(path=filename, full_page=True)
                logger.info(f"📸 Screenshot saved: {filename}")
                
        except Exception as e:
            logger.error(f"Failed to capture screenshot: {e}")
