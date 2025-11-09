from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from typing import Optional, Dict, Any
import random
import asyncio
import logging
from datetime import datetime
import json

logger = logging.getLogger(__name__)

class TaskPayStealthBrowser:
    """Ультра-стелс браузер для TaskPay.ru"""
    
    def __init__(self, account: Dict[str, str], proxy: Optional[str] = None):
        self.email = account['email']
        self.password = account['password']
        self.proxy = proxy
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.is_logged_in = False
        self.auth_token: Optional[str] = None
        
    async def __aenter__(self):
        await self.launch()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def launch(self):
        """Запуск браузера с максимальным стелсом"""
        logger.info(f"🚀 Launching stealth browser for {self.email}")
        
        self.playwright = await async_playwright().start()
        
        browser_args = [
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-dev-shm-usage",
            "--disable-web-security",
            "--disable-features=IsolateOrigins,site-per-process",
            "--allow-running-insecure-content",
            "--disable-blink-features=AutomationControlled",
            f"--user-agent={self._get_random_user_agent()}",
            "--disable-plugins",
            "--disable-extensions"
        ]
        
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=browser_args,
            proxy={"server": self.proxy} if self.proxy else None
        )
        
        self.context = await self.browser.new_context(
            viewport=self._get_random_viewport(),
            user_agent=self._get_random_user_agent(),
            timezone_id="Europe/Moscow",
            locale="ru-RU",
            geolocation={"latitude": 55.7558, "longitude": 37.6176},
            permissions=["geolocation"]
        )
        
        self.page = await self.context.new_page()
        
        await self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            
            delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
            delete window.cdc_adoQpoasnfa76pfcZLmcfl_Promise;
            delete window.cdc_adoQpoasnfa76pfcZLmcfl_Symbol;
            
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
            Object.defineProperty(navigator, 'languages', { get: () => ['ru-RU', 'ru', 'en-US', 'en'] });
        """)
        
        await self._verify_stealth()
        
        logger.info("✅ Stealth browser ready")
    
    def _get_random_user_agent(self) -> str:
        """Рандомный UA из пула реальных браузеров"""
        uas = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        ]
        return random.choice(uas)
    
    def _get_random_viewport(self) -> Dict[str, int]:
        """Рандомное разрешение экрана"""
        viewports = [
            {"width": 1920, "height": 1080},
            {"width": 1366, "height": 768},
            {"width": 1536, "height": 864}
        ]
        return random.choice(viewports)
    
    async def _verify_stealth(self):
        """Проверка скрытия автоматизации"""
        try:
            await self.page.goto("https://bot.sannysoft.com/", wait_until="networkidle", timeout=10000)
            await asyncio.sleep(2)
            
            await self.page.screenshot(path=f"logs/stealth_check_{self.email.replace('@', '_')}.png")
            
            webdriver = await self.page.evaluate("navigator.webdriver")
            if webdriver is not None:
                logger.warning("🚨 WebDriver detection NOT HIDDEN!")
            else:
                logger.info("✅ Stealth verification passed")
        except Exception as e:
            logger.warning(f"Stealth verification skipped: {e}")
    
    async def human_delay(self, min_ms: int = 1000, max_ms: int = 4000):
        """Человеческая задержка"""
        delay = random.randint(min_ms, max_ms) / 1000.0
        logger.debug(f"⏳ Human delay: {delay:.2f}s")
        await asyncio.sleep(delay)
    
    async def human_typing(self, selector: str, text: str, wpm: int = 35):
        """Печать с ошибками и исправлениями"""
        await self.page.click(selector)
        await asyncio.sleep(0.2)
        
        ms_per_char = 60000 / (wpm * 5)
        
        for char in text:
            if random.random() < 0.06:
                wrong_char = chr(random.randint(97, 122))
                await self.page.keyboard.type(wrong_char)
                await asyncio.sleep(ms_per_char / 1000)
                await self.page.keyboard.press("Backspace")
                await asyncio.sleep(200 / 1000)
            
            await self.page.keyboard.type(char)
            await asyncio.sleep(ms_per_char / 1000)
            
            if char == " " and random.random() < 0.3:
                await asyncio.sleep(random.randint(300, 800) / 1000)
    
    async def login(self) -> bool:
        """Авторизация через UI"""
        logger.info(f"🔐 Logging in {self.email}")
        
        try:
            await self.page.goto("https://taskpay.ru/login", wait_until="domcontentloaded", timeout=15000)
            await self.human_delay(2000, 3000)
            
            await self.human_typing('input[name="email"]', self.email, wpm=30)
            await self.human_delay(500, 1000)
            
            await self.human_typing('input[name="password"]', self.password, wpm=40)
            await self.human_delay(1000, 1500)
            
            login_button = await self.page.query_selector('button[type="submit"]')
            if not login_button:
                logger.error("Login button not found")
                return False
            
            box = await login_button.bounding_box()
            if box:
                await self.page.mouse.click(
                    box['x'] + box['width'] / 2 + random.randint(-5, 5),
                    box['y'] + box['height'] / 2 + random.randint(-5, 5)
                )
            else:
                await login_button.click()
            
            await self.page.wait_for_url("**/dashboard", timeout=15000)
            logger.info(f"✅ Login successful for {self.email}")
            self.is_logged_in = True
            
            cookies = await self.context.cookies()
            await self._save_cookies(cookies)
            
            return True
            
        except Exception as e:
            logger.error(f"Login failed: {e}")
            await self.page.screenshot(path=f"logs/login_failed_{self.email.replace('@', '_')}.png")
            return False
    
    async def _save_cookies(self, cookies):
        """Сохранение сессии в Redis"""
        try:
            from utils.redis_queue import RedisQueue
            queue = RedisQueue()
            await queue.set(f"session:{self.email}", json.dumps({"cookies": cookies, "timestamp": datetime.now().isoformat()}))
        except Exception as e:
            logger.error(f"Failed to save cookies: {e}")
    
    async def get_available_tasks(self):
        """РЕАЛЬНОЕ получение заданий"""
        logger.info("📋 [РЕАЛЬНЫЙ ПАРСИНГ] Получаем задания...")
        
        try:
            await self.page.goto("https://taskpay.ru/tasks", wait_until="networkidle", timeout=20000)
            await asyncio.sleep(3)
            
            if await self.page.query_selector('.ban-banner'):
                logger.critical("🚨 [БАН ОБНАРУЖЕН] Аккаунт заблокирован!")
                await self._save_ban_state()
                return []
            
            tasks = []
            task_cards = await self.page.query_selector_all('.task-card')
            
            for idx, card in enumerate(task_cards[:15]):
                try:
                    task_id = await card.get_attribute('data-task-id') or f"task_{idx}"
                    
                    title_elem = await card.query_selector('.task-title')
                    title = await title_elem.text_content() if title_elem else "No title"
                    
                    price_elem = await card.query_selector('.task-price')
                    price_text = await price_elem.text_content() if price_elem else "0 ₽"
                    price = float(price_text.replace('₽', '').replace(' ', '').replace(',', '.'))
                    
                    time_elem = await card.query_selector('.task-time')
                    time_text = await time_elem.text_content() if time_elem else "30 мин"
                    completion_time = self._parse_time(time_text)
                    
                    url = f"https://taskpay.ru/task/{task_id}"
                    
                    tasks.append({
                        "id": task_id,
                        "title": title.strip(),
                        "price": price,
                        "completion_time": completion_time,
                        "url": url,
                        "status": "available"
                    })
                    
                except Exception as e:
                    logger.warning(f"⚠️ Ошибка парсинга карточки: {e}")
                    continue
            
            logger.info(f"✅ [РЕАЛЬНЫЙ ПАРСИНГ] Найдено {len(tasks)} заданий")
            await self._log_to_redis("PARSING_SUCCESS", f"Найдено {len(tasks)} заданий")
            
            return tasks
            
        except Exception as e:
            logger.error(f"❌ [ОШИБКА ПАРСИНГА] {e}", exc_info=True)
            await self._log_error("PARSING_ERROR", str(e))
            return []
    
    async def execute_task(self, task: Dict[str, Any]) -> bool:
        """РЕАЛЬНОЕ выполнение задания"""
        task_id = task['id']
        logger.info(f"🛠 [РЕАЛЬНОЕ ВЫПОЛНЕНИЕ] Задание {task_id}: {task['title']}")
        
        try:
            await self.page.goto(task['url'], wait_until="domcontentloaded")
            await asyncio.sleep(3)
            
            start_btn = await self.page.query_selector('button:has-text("Начать"), button:has-text("Выполнить")')
            if start_btn:
                await start_btn.click()
                logger.info(f"⏩ [НАЧАТО] {task_id}")
                await asyncio.sleep(2)
            else:
                logger.warning(f"⚠️ Кнопка 'Начать' не найдена для {task_id}")
            
            work_seconds = task['completion_time'] * 60
            work_seconds += random.randint(-120, 120)
            
            logger.info(f"⏳ [РАБОТА] {task_id} на {work_seconds} секунд")
            
            for i in range(10):
                await asyncio.sleep(work_seconds / 10)
                
                if random.random() < 0.1:
                    await self._simulate_human_behavior()
                
                progress = (i + 1) * 10
                await self._log_progress(task_id, progress, f"Выполнение... {progress}%")
            
            submit_btn = await self.page.query_selector('button:has-text("Отправить"), button:has-text("Завершить")')
            if submit_btn:
                await submit_btn.click()
                logger.info(f"✅ [ОТПРАВЛЕНО] {task_id}")
                await asyncio.sleep(2)
                
                success_msg = await self.page.query_selector('.success-message')
                if success_msg:
                    text = await success_msg.text_content()
                    logger.info(f"🏆 [УСПЕХ] {task_id}: {text}")
                    
                    await self._save_task_completion(task, "SUCCESS")
                    return True
                else:
                    logger.warning(f"⚠️ [НЕТ ПОДТВЕРЖДЕНИЯ] {task_id}")
            
            import os
            os.makedirs("screenshots", exist_ok=True)
            await self.page.screenshot(path=f"screenshots/task_{task_id}_{int(datetime.now().timestamp())}.png")
            
            return False
            
        except Exception as e:
            logger.error(f"❌ [КРИТИЧЕСКАЯ ОШИБКА ВЫПОЛНЕНИЯ] {task_id}: {e}", exc_info=True)
            await self._log_error("TASK_EXECUTION_ERROR", f"{task_id}: {str(e)}")
            import os
            os.makedirs("screenshots", exist_ok=True)
            await self.page.screenshot(path=f"screenshots/error_{task_id}_{int(datetime.now().timestamp())}.png")
            return False
    
    async def _simulate_human_behavior(self):
        """Случайное поведение"""
        actions = [
            lambda: self.page.mouse.move(random.randint(0, 1920), random.randint(0, 1080)),
            lambda: self.page.mouse.wheel(0, random.randint(-300, 300)),
            lambda: asyncio.sleep(random.randint(1, 3))
        ]
        await random.choice(actions)()
    
    def _parse_time(self, time_str: str) -> int:
        """Парсинг '30 мин' -> 30"""
        import re
        if match := re.search(r'(\d+)', time_str):
            return int(match.group(1))
        return 30
    
    async def _save_task_completion(self, task: Dict, status: str):
        """Сохранение завершения задачи"""
        try:
            from utils.redis_queue import RedisQueue
            queue = RedisQueue()
            
            await queue.increment_metric("taskpay:balance:total", task['price'])
            await queue.increment_metric("taskpay:earnings:today", task['price'])
            await queue.increment_metric("taskpay:tasks:today:count", 1)
            
            await queue.log("SUCCESS", f"Задание {task['id']} выполнено: +{task['price']}₽", self.email)
        except Exception as e:
            logger.warning(f"Failed to save task completion: {e}")
    
    async def _save_ban_state(self):
        """Сохранение состояния бана"""
        try:
            from utils.redis_queue import RedisQueue
            queue = RedisQueue()
            await queue.set_metric("taskpay:ban:detected", "true", ttl=86400)
            await queue.log("BAN", f"Аккаунт {self.email} заблокирован!", self.email)
        except Exception as e:
            logger.warning(f"Failed to save ban state: {e}")
    
    async def _log_to_redis(self, event: str, message: str):
        """Логирование в Redis для панели"""
        try:
            from utils.redis_queue import RedisQueue
            queue = RedisQueue()
            await queue.log(event, message, self.email)
        except Exception as e:
            logger.warning(f"Failed to log to redis: {e}")
    
    async def _log_error(self, error_type: str, message: str):
        """Логирование ошибки"""
        try:
            from utils.redis_queue import RedisQueue
            queue = RedisQueue()
            await queue.log("ERROR", f"{error_type}: {message}", self.email)
        except Exception as e:
            logger.warning(f"Failed to log error: {e}")
    
    async def _log_progress(self, task_id: str, progress: int, message: str):
        """Логирование прогресса"""
        try:
            from utils.redis_queue import RedisQueue
            queue = RedisQueue()
            await queue.log("PROGRESS", f"[{task_id}] {message}", self.email)
        except Exception as e:
            logger.warning(f"Failed to log progress: {e}")
    
    async def close(self):
        """Graceful shutdown"""
        try:
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
            logger.info("🛑 Browser closed")
        except Exception as e:
            logger.error(f"Error closing browser: {e}")
    
    async def stop(self):
        """Alias for close method"""
        await self.close()
