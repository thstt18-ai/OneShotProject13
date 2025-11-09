import asyncio
import logging
from typing import Dict, Optional
from datetime import datetime
import json
from automation.stealth_browser import TaskPayStealthBrowser
from automation.human_emulator import HumanEmulator
from automation.auth_manager import AuthManager
from platforms.taskpay_scraper import TaskPayScraper
from platforms.taskpay_executor import TaskPayExecutor
from utils.redis_queue import RedisQueue

logger = logging.getLogger(__name__)

class BrowserWorker:
    """Воркер для браузерных задач"""
    
    def __init__(self, account: Dict[str, str], proxy: Optional[str] = None):
        self.account = account
        self.proxy = proxy
        self.worker_id = f"worker_{account['email']}"
        self.queue = RedisQueue()
        self.auth_manager = AuthManager()
        self.is_running = False
        self.tasks_completed = 0
        self.earnings_today = 0.0
    
    async def run_forever(self):
        """Главный цикл воркера"""
        logger.info(f"🚀 Starting worker for {self.account['email']}")
        self.is_running = True
        
        await self.queue.set(f"{self.worker_id}:active", "true")
        
        while self.is_running:
            try:
                if await self._check_emergency_stop():
                    logger.warning("🚨 Emergency stop detected")
                    break
                
                if await self._check_pause():
                    logger.info("⏸️ Worker paused")
                    await asyncio.sleep(300)
                    continue
                
                await self._work_cycle()
                
                await asyncio.sleep(60)
                
            except Exception as e:
                logger.error(f"Worker error: {e}")
                await asyncio.sleep(300)
        
        await self.queue.delete(f"{self.worker_id}:active")
        logger.info(f"🛑 Worker stopped for {self.account['email']}")
    
    async def _work_cycle(self):
        """Один цикл работы"""
        logger.info(f"🔄 Starting work cycle for {self.account['email']}")
        
        async with TaskPayStealthBrowser(self.account, self.proxy) as browser:
            human = HumanEmulator(profile="casual")
            
            if not await human.is_active_hours():
                logger.info("😴 Outside activity hours")
                await human.wait_until_active_hours()
                return
            
            if not browser.is_logged_in:
                if not await browser.login():
                    logger.error("❌ Login failed")
                    return
            
            scraper = TaskPayScraper(browser)
            executor = TaskPayExecutor(browser, human)
            
            balance = await scraper.get_balance()
            await self.queue.set("taskpay:balance:total", str(balance))
            
            tasks_today = await scraper.get_completed_tasks_today()
            
            if await self._check_daily_limits(tasks_today):
                logger.info("📊 Daily limits reached")
                return
            
            available_tasks = await scraper.get_available_tasks()
            
            if not available_tasks:
                logger.info("No tasks available")
                return
            
            for task in available_tasks[:5]:
                if await self._check_emergency_stop():
                    break
                
                if human.should_take_break():
                    await human.take_break()
                
                success = await executor.execute_task(task)
                
                if success:
                    self.tasks_completed += 1
                    self.earnings_today += task.get('price', 0)
                    
                    await self._update_metrics(task)
                
                await human.human_delay(30000, 120000)
    
    async def _check_emergency_stop(self) -> bool:
        """Проверка аварийной остановки"""
        stop_flag = await self.queue.get("emergency:stop:global")
        worker_stop = await self.queue.get(f"{self.worker_id}:should_stop")
        
        return stop_flag == "true" or worker_stop == "true"
    
    async def _check_pause(self) -> bool:
        """Проверка паузы"""
        pause_flag = await self.queue.get(f"account:{self.account['email']}:paused")
        return pause_flag == "true"
    
    async def _check_daily_limits(self, tasks_today: int) -> bool:
        """Проверка дневных лимитов"""
        import os
        max_tasks = int(os.getenv('MAX_TASKS_PER_DAY', '50'))
        max_earnings = float(os.getenv('MAX_EARNINGS_PER_DAY', '250'))
        
        if tasks_today >= max_tasks:
            logger.warning(f"📊 Max tasks limit reached: {tasks_today}/{max_tasks}")
            return True
        
        if self.earnings_today >= max_earnings:
            logger.warning(f"💰 Max earnings limit reached: {self.earnings_today}/{max_earnings}")
            return True
        
        return False
    
    async def _update_metrics(self, task: Dict):
        """Обновление метрик"""
        hour_key = datetime.now().hour
        
        await self.queue.incr(f"account:{self.account['email']}:tasks:{hour_key}")
        await self.queue.incr("taskpay:tasks:today:count")
        
        current_earnings = await self.queue.get("taskpay:earnings:today") or "0"
        new_earnings = float(current_earnings) + task.get('price', 0)
        await self.queue.set("taskpay:earnings:today", str(new_earnings))
        
        hour_earnings = await self.queue.get(f"taskpay:earnings:hour:{hour_key}") or "0"
        new_hour_earnings = float(hour_earnings) + task.get('price', 0)
        await self.queue.set(f"taskpay:earnings:hour:{hour_key}", str(new_hour_earnings))
        
        logger.info(f"📊 Metrics updated: tasks={self.tasks_completed}, earnings={self.earnings_today:.2f}₽")
    
    async def stop(self):
        """Остановка воркера"""
        self.is_running = False
        await self.queue.set(f"{self.worker_id}:should_stop", "true", ttl=3600)
        logger.info(f"🛑 Stop signal sent to {self.worker_id}")
