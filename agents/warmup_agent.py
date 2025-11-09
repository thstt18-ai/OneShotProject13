import asyncio
import logging
from typing import Dict, Optional
from datetime import datetime, timedelta
import json
from automation.stealth_browser import TaskPayStealthBrowser
from automation.human_emulator import HumanEmulator
from platforms.taskpay_scraper import TaskPayScraper
from platforms.taskpay_executor import TaskPayExecutor
from utils.redis_queue import RedisQueue

logger = logging.getLogger(__name__)

class WarmupAgent:
    """7-дневный прогрев аккаунтов"""
    
    def __init__(self, account: Dict[str, str], proxy: Optional[str] = None):
        self.account = account
        self.proxy = proxy
        self.queue = RedisQueue()
        self.schedule = self._load_schedule()
    
    def _load_schedule(self) -> Dict:
        """Загрузка расписания прогрева"""
        try:
            with open("config/warmup_schedule.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                return data["warmup_plan"]
        except FileNotFoundError:
            logger.error("Warmup schedule not found")
            return {}
    
    async def get_warmup_day(self) -> int:
        """Определение текущего дня прогрева"""
        start_date_key = f"warmup:{self.account['email']}:start_date"
        start_date_str = await self.queue.get(start_date_key)
        
        if not start_date_str:
            await self.queue.set(start_date_key, datetime.now().isoformat())
            return 1
        
        start_date = datetime.fromisoformat(start_date_str)
        days_passed = (datetime.now() - start_date).days + 1
        
        if days_passed > 7:
            logger.info("✅ Warmup completed, using post-warmup settings")
            return 8
        
        return days_passed
    
    async def get_day_config(self) -> Dict:
        """Получение конфигурации для текущего дня"""
        day = await self.get_warmup_day()
        
        if day > 7:
            return self.schedule.get("post_warmup", {})
        
        schedules = self.schedule.get("daily_schedules", [])
        for schedule in schedules:
            if schedule["day"] == day:
                return schedule
        
        return {}
    
    async def run_warmup_day(self):
        """Выполнение заданий согласно дневному плану"""
        day = await self.get_warmup_day()
        config = await self.get_day_config()
        
        if not config:
            logger.error("No config found for current day")
            return
        
        logger.info(f"🔥 Starting warmup day {day} for {self.account['email']}")
        logger.info(f"📋 Plan: max_tasks={config.get('max_tasks')}, max_earnings={config.get('max_earnings')}")
        
        async with TaskPayStealthBrowser(self.account, self.proxy) as browser:
            human = HumanEmulator(profile="casual")
            
            if not await browser.login():
                logger.error("Login failed")
                return
            
            scraper = TaskPayScraper(browser)
            executor = TaskPayExecutor(browser, human)
            
            tasks_completed = 0
            earnings_today = 0.0
            
            max_tasks = config.get("max_tasks", 5)
            max_earnings = config.get("max_earnings", 25)
            
            actions = config.get("actions", [])
            for action in actions:
                await self._perform_action(action, browser, scraper, human)
                await human.human_delay(5000, 15000)
            
            available_tasks = await scraper.get_available_tasks()
            
            for task in available_tasks:
                if tasks_completed >= max_tasks:
                    logger.info(f"📊 Max tasks reached: {tasks_completed}/{max_tasks}")
                    break
                
                if earnings_today >= max_earnings:
                    logger.info(f"💰 Max earnings reached: {earnings_today:.2f}/{max_earnings}")
                    break
                
                if await self._should_execute_task(task, config):
                    success = await executor.execute_task(task)
                    
                    if success:
                        tasks_completed += 1
                        earnings_today += task.get('price', 0)
                        
                        logger.info(f"✅ Task {tasks_completed}/{max_tasks} completed, earned {task.get('price', 0)}₽")
                    
                    interval = config.get("task_interval_minutes", {"min": 30, "max": 120})
                    delay_seconds = random.randint(interval["min"], interval["max"]) * 60
                    
                    logger.info(f"⏳ Waiting {delay_seconds // 60} minutes until next task")
                    await asyncio.sleep(delay_seconds)
            
            await self._save_day_stats(day, tasks_completed, earnings_today)
            
            logger.info(f"✅ Warmup day {day} completed: {tasks_completed} tasks, {earnings_today:.2f}₽")
    
    async def _perform_action(self, action: str, browser, scraper, human):
        """Выполнение специфичного действия"""
        logger.info(f"🎬 Performing action: {action}")
        
        try:
            if action == "login":
                logger.info("Already logged in")
            
            elif action == "browse_tasks":
                await browser.page.goto("https://taskpay.ru/tasks", wait_until="networkidle", timeout=15000)
                await human.random_scroll(browser.page)
                await human.human_delay(5000, 15000)
            
            elif action == "view_profile":
                await browser.page.goto("https://taskpay.ru/profile", wait_until="networkidle", timeout=15000)
                await human.human_delay(3000, 8000)
            
            elif action == "check_balance":
                balance = await scraper.get_balance()
                logger.info(f"💰 Current balance: {balance}₽")
            
            elif action == "update_profile":
                await browser.page.goto("https://taskpay.ru/settings", wait_until="networkidle", timeout=15000)
                await human.random_scroll(browser.page)
                await human.human_delay(5000, 10000)
            
            else:
                logger.info(f"Unknown action: {action}")
        
        except Exception as e:
            logger.error(f"Action failed: {action} - {e}")
    
    async def _should_execute_task(self, task: Dict, config: Dict) -> bool:
        """Проверка, стоит ли выполнять задание"""
        activity_hours = config.get("activity_hours", {})
        current_hour = datetime.now().hour
        
        if not (activity_hours.get("start", 9) <= current_hour < activity_hours.get("end", 23)):
            return False
        
        return True
    
    async def _save_day_stats(self, day: int, tasks: int, earnings: float):
        """Сохранение статистики дня"""
        stats = {
            "day": day,
            "tasks_completed": tasks,
            "earnings": earnings,
            "timestamp": datetime.now().isoformat()
        }
        
        await self.queue.set(
            f"warmup:{self.account['email']}:day_{day}:stats",
            json.dumps(stats)
        )
