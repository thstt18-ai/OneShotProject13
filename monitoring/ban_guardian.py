import asyncio
import logging
from typing import Dict
from datetime import datetime
import json
from automation.stealth_browser import TaskPayStealthBrowser
from utils.redis_queue import RedisQueue

logger = logging.getLogger(__name__)

class BanGuardian:
    """Система раннего обнаружения бана"""
    
    def __init__(self):
        self.queue = RedisQueue()
        self.alert_threshold = {
            "success_rate": 0.75,
            "task_speed": 45,
            "consecutive_errors": 5
        }
    
    async def watch_account(self, account: Dict[str, str]):
        """Фоновый мониторинг аккаунта"""
        logger.info(f"👁️  Starting guardian for {account['email']}")
        
        while True:
            try:
                metrics = await self._collect_metrics(account)
                
                if await self._is_anomaly_detected(account, metrics):
                    await self._handle_anomaly(account, metrics)
                
                if await self._check_ban_page(account):
                    await self._handle_ban_detected(account)
                
                await asyncio.sleep(300)
                
            except Exception as e:
                logger.error(f"Guardian error for {account['email']}: {e}")
                await asyncio.sleep(60)
    
    async def _collect_metrics(self, account: Dict[str, str]) -> Dict[str, float]:
        """Сбор метрик за последний час"""
        hour_key = datetime.now().hour
        
        tasks_done = int(await self.queue.get(f"account:{account['email']}:tasks:{hour_key}") or 0)
        errors = int(await self.queue.get(f"account:{account['email']}:errors:{hour_key}") or 0)
        earnings = float(await self.queue.get(f"account:{account['email']}:earnings:{hour_key}") or 0)
        
        total_attempts = tasks_done + errors
        success_rate = tasks_done / total_attempts if total_attempts > 0 else 1.0
        
        return {
            "tasks_done": tasks_done,
            "errors": errors,
            "success_rate": success_rate,
            "earnings": earnings,
            "tasks_per_hour": tasks_done
        }
    
    async def _is_anomaly_detected(self, account: Dict[str, str], metrics: Dict[str, float]) -> bool:
        """ML-анализ аномалий"""
        if metrics["success_rate"] < self.alert_threshold["success_rate"]:
            logger.warning(f"⚠️ Low success rate for {account['email']}: {metrics['success_rate']:.1%}")
            return True
        
        if metrics["tasks_per_hour"] > self.alert_threshold["task_speed"]:
            logger.warning(f"⚠️ Too fast for {account['email']}: {metrics['tasks_per_hour']} tasks/hour")
            return True
        
        if metrics["errors"] >= self.alert_threshold["consecutive_errors"]:
            logger.warning(f"⚠️ Error spike for {account['email']}: {metrics['errors']} errors")
            return True
        
        return False
    
    async def _check_ban_page(self, account: Dict[str, str]) -> bool:
        """Проверка страницы на наличие бан-баннера"""
        try:
            async with TaskPayStealthBrowser(account) as browser:
                if not await browser.login():
                    return False
                
                await browser.page.goto("https://taskpay.ru/profile", wait_until="networkidle", timeout=15000)
                await asyncio.sleep(2)
                
                ban_selectors = [
                    '.ban-banner',
                    '.account-suspended',
                    '.access-denied',
                    'text=/заблокирован|бан|suspended/i'
                ]
                
                for selector in ban_selectors:
                    if await browser.page.query_selector(selector):
                        await browser.page.screenshot(path=f"logs/ban_detected_{account['email'].replace('@', '_')}_{int(datetime.now().timestamp())}.png")
                        return True
                
                return False
                
        except Exception as e:
            logger.error(f"Ban check error: {e}")
            return False
    
    async def _handle_anomaly(self, account: Dict[str, str], metrics: Dict[str, float]):
        """Обработка аномалии"""
        message = f"""
🚨 **Guardian Alert: {account['email']}**

📊 Метрики:
• Success Rate: {metrics['success_rate']:.1%}
• Speed: {metrics['tasks_per_hour']} задач/час
• Errors: {metrics['errors']}

⏸️ Аккаунт приостановлен на 2 часа
        """
        
        try:
            from telegram.bot_main import send_admin_alert
            await send_admin_alert(message)
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")
        
        await self.queue.set(f"account:{account['email']}:paused", "true", ttl=7200)
    
    async def _handle_ban_detected(self, account: Dict[str, str]):
        """Обработка бана"""
        logger.critical(f"🚨 BAN DETECTED: {account['email']}")
        
        from utils.emergency_stop import trigger_emergency_stop
        await trigger_emergency_stop()
        
        try:
            from telegram.bot_main import send_admin_alert
            await send_admin_alert(f"🚨🚨🚨 BAN DETECTED: {account['email']}\nСистема остановлена!")
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")
    
    async def check_all_accounts(self) -> bool:
        """Проверка всех аккаунтов разом"""
        accounts_raw = await self.queue.get("taskpay:accounts:all")
        if not accounts_raw:
            return False
        
        accounts = json.loads(accounts_raw)
        
        for account in accounts:
            if await self._check_ban_page(account):
                return True
        
        return False
