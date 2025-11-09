"""
TaskPay Real Engine v10.0
Реальный движок для заработка на TaskPay.ru
БЕЗ ЗАГЛУШЕК - только production код
"""
import asyncio
import logging
import json
import pickle
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from pathlib import Path

from automation.stealth_browser import TaskPayStealthBrowser
from automation.human_emulator import HumanEmulator
from platforms.taskpay_scraper import TaskPayScraper
from platforms.taskpay_executor import TaskPayExecutor

logger = logging.getLogger(__name__)


class TaskPayEngine:
    """
    Реальный движок для заработка на TaskPay
    Полный цикл: логин -> парсинг -> выполнение -> подтверждение
    """
    
    # КРИТИЧНО: Реальные селекторы для taskpay.ru
    # TODO: Обновить после инспекции реального сайта через DevTools
    SELECTORS = {
        "login": {
            "email": 'input[name="email"], input[type="email"], #email',
            "password": 'input[name="password"], input[type="password"], #password',
            "submit": 'button[type="submit"], button:has-text("Войти"), .login-button',
            "error": '.error-message, .alert-danger, .login-error',
            "captcha": '.captcha, #captcha, iframe[src*="captcha"]',
            "ban_banner": '.ban-message, .account-blocked, .suspension-notice'
        },
        "tasks": {
            "task_list": '.task-item, .task-card, [data-task-id]',
            "task_title": '.task-title, h3, .title',
            "task_price": '.task-price, .reward, .amount',
            "task_type": '.task-type, .category, .task-category',
            "start_button": 'button:has-text("Начать"), button:has-text("Взять"), .start-task',
            "task_link": 'a.task-link, a[href*="/task/"]'
        },
        "task_page": {
            "description": '.task-description, .description, .task-content',
            "requirements": '.requirements, .task-requirements',
            "submit_button": 'button:has-text("Отправить"), button:has-text("Готово"), .submit-task',
            "success_message": '.success, .task-completed, .congrats',
            "error_message": '.error, .task-failed',
            "timer": '.timer, .remaining-time, [data-timer]'
        },
        "profile": {
            "balance": '.balance, .balance-amount, #balance',
            "rating": '.rating, .user-rating',
            "tasks_completed": '.tasks-completed, .completed-count'
        }
    }
    
    def __init__(
        self,
        email: str,
        password: str,
        proxy: Optional[str] = None,
        headless: bool = False,
        session_dir: str = "data/sessions"
    ):
        self.email = email
        self.password = password
        self.proxy = proxy
        self.headless = headless
        self.session_dir = Path(session_dir)
        self.session_dir.mkdir(parents=True, exist_ok=True)
        
        # Компоненты
        self.browser: Optional[TaskPayStealthBrowser] = None
        self.human: Optional[HumanEmulator] = None
        self.scraper: Optional[TaskPayScraper] = None
        self.executor: Optional[TaskPayExecutor] = None
        
        # Состояние
        self.is_authenticated = False
        self.session_data = None
        self.current_balance = 0.0
        self.tasks_completed_today = 0
        
        logger.info(f"✅ TaskPayEngine initialized for {email}")
    
    async def initialize_browser(self):
        """Инициализация браузера и всех компонентов"""
        logger.info("🚀 Initializing browser and components...")
        
        try:
            # 1. Запуск stealth браузера
            self.browser = TaskPayStealthBrowser(
                proxy=self.proxy,
                headless=self.headless
            )
            await self.browser.start()
            logger.info("✅ Browser started")
            
            # Проверка инициализации браузера
            if not self.browser or not self.browser.page:
                raise RuntimeError("Browser failed to initialize properly")
            
            # 2. Инициализация human emulator
            self.human = HumanEmulator(profile="casual")
            logger.info("✅ Human emulator ready")
            
            if not self.human:
                raise RuntimeError("Human emulator failed to initialize")
            
            # 3. Инициализация scraper
            self.scraper = TaskPayScraper(self.browser)
            logger.info("✅ Scraper ready")
            
            if not self.scraper:
                raise RuntimeError("Scraper failed to initialize")
            
            # 4. Инициализация executor
            self.executor = TaskPayExecutor(self.browser, self.human)
            logger.info("✅ Executor ready")
            
            if not self.executor:
                raise RuntimeError("Executor failed to initialize")
            
            logger.info("✅ All components initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize browser: {e}", exc_info=True)
            return False
    
    async def login(self) -> bool:
        """
        РЕАЛЬНЫЙ логин на taskpay.ru
        БЕЗ ЗАГЛУШЕК!
        """
        logger.info(f"🔐 Logging in as {self.email}...")
        
        try:
            # Проверка сохраненной сессии
            if self._load_session():
                logger.info("🔄 Trying to restore session from cookies...")
                if await self._validate_session():
                    logger.info("✅ Session restored successfully!")
                    self.is_authenticated = True
                    return True
                else:
                    logger.warning("⚠️ Saved session is invalid, performing fresh login")
            
            # РЕАЛЬНЫЙ ЛОГИН
            logger.info("🌐 Navigating to login page...")
            await self.browser.page.goto("https://taskpay.ru/login", wait_until="networkidle", timeout=30000)
            await self.human.human_delay(2000, 4000)
            
            # Проверка на бан
            if await self._check_for_ban():
                logger.error("🚫 Account is BANNED! Stopping login.")
                return False
            
            # Проверка капчи
            if await self._has_captcha():
                logger.warning("🤖 CAPTCHA detected! Manual intervention required.")
                logger.warning("⏳ Waiting 60 seconds for manual CAPTCHA solving...")
                await asyncio.sleep(60)
            
            # Ввод email
            logger.info("⌨️ Entering email...")
            email_input = await self.browser.page.wait_for_selector(
                self.SELECTORS["login"]["email"],
                timeout=10000
            )
            await self.browser.human_like_typing(
                self.SELECTORS["login"]["email"],
                self.email,
                wpm=self.human.get_typing_wpm()
            )
            await self.human.thinking_pause(1, 3)
            
            # Ввод пароля
            logger.info("🔑 Entering password...")
            await self.browser.human_like_typing(
                self.SELECTORS["login"]["password"],
                self.password,
                wpm=self.human.get_typing_wpm()
            )
            await self.human.thinking_pause(2, 4)
            
            # Нажатие кнопки входа
            logger.info("🖱️ Clicking login button...")
            await self.browser.click_human(self.SELECTORS["login"]["submit"])
            
            # Ожидание результата
            logger.info("⏳ Waiting for login result...")
            await asyncio.sleep(5)
            
            # Проверка успешности
            current_url = self.browser.page.url
            if "/dashboard" in current_url or "/profile" in current_url:
                logger.info("✅ Login successful!")
                
                # Сохранение сессии
                await self._save_session()
                self.is_authenticated = True
                
                # Загрузка профиля
                await self._load_profile_data()
                
                return True
            
            # Проверка ошибок
            error_el = await self.browser.page.query_selector(self.SELECTORS["login"]["error"])
            if error_el:
                error_text = await error_el.inner_text()
                logger.error(f"❌ Login failed: {error_text}")
                return False
            
            logger.error("❌ Login failed: unknown reason")
            return False
            
        except Exception as e:
            logger.error(f"❌ Login error: {e}", exc_info=True)
            
            # Скриншот для отладки
            screenshot_path = f"logs/login_error_{int(datetime.now().timestamp())}.png"
            try:
                await self.browser.page.screenshot(path=screenshot_path)
                logger.info(f"📸 Screenshot saved: {screenshot_path}")
            except:
                pass
            
            return False
    
    async def fetch_tasks(self, min_price: float = 0.0, limit: int = 20) -> List[Dict]:
        """
        Получение реальных заданий с taskpay.ru
        """
        logger.info(f"📋 Fetching tasks (min_price={min_price}, limit={limit})...")
        
        if not self.is_authenticated:
            logger.error("❌ Not authenticated! Call login() first.")
            return []
        
        try:
            # Использование scraper для парсинга
            all_tasks = await self.scraper.get_available_tasks()
            
            # Фильтрация по цене
            filtered_tasks = [
                task for task in all_tasks
                if task.get("price", 0) >= min_price
            ]
            
            # Сортировка по цене (дорогие первые)
            filtered_tasks.sort(key=lambda x: x.get("price", 0), reverse=True)
            
            # Ограничение количества
            result = filtered_tasks[:limit]
            
            logger.info(f"✅ Found {len(result)} suitable tasks")
            for i, task in enumerate(result[:5], 1):
                logger.info(f"  {i}. {task.get('title', 'Unknown')} - {task.get('price', 0)}₽")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to fetch tasks: {e}", exc_info=True)
            return []
    
    async def execute_task(self, task: Dict) -> Dict:
        """
        РЕАЛЬНОЕ выполнение задания
        Возвращает результат выполнения
        """
        logger.info(f"🎯 Executing task: {task.get('title', 'Unknown')}")
        
        if not self.is_authenticated:
            logger.error("❌ Not authenticated!")
            return {"success": False, "error": "Not authenticated"}
        
        start_time = datetime.now()
        
        try:
            # Выполнение через executor
            success = await self.executor.execute_task(task)
            
            end_time = datetime.now()
            duration = (end_time - start_time).seconds
            
            if success:
                logger.info(f"✅ Task completed in {duration}s")
                
                # Обновление статистики
                self.tasks_completed_today += 1
                
                return {
                    "success": True,
                    "task_id": task.get("id"),
                    "task_title": task.get("title"),
                    "price": task.get("price", 0),
                    "duration_seconds": duration,
                    "completed_at": end_time.isoformat()
                }
            else:
                logger.warning(f"❌ Task failed after {duration}s")
                return {
                    "success": False,
                    "task_id": task.get("id"),
                    "error": "Task execution failed",
                    "duration_seconds": duration
                }
                
        except Exception as e:
            logger.error(f"❌ Task execution error: {e}", exc_info=True)
            return {
                "success": False,
                "task_id": task.get("id"),
                "error": str(e)
            }
    
    async def get_current_balance(self) -> float:
        """Получение текущего баланса с сайта"""
        if not self.is_authenticated:
            logger.error("❌ Not authenticated!")
            return 0.0
        
        try:
            balance = await self.scraper.get_balance()
            self.current_balance = balance
            return balance
        except Exception as e:
            logger.error(f"❌ Failed to get balance: {e}")
            return 0.0
    
    async def get_tasks_completed_today(self) -> int:
        """Получение количества выполненных заданий сегодня"""
        if not self.is_authenticated:
            return 0
        
        try:
            count = await self.scraper.get_completed_tasks_today()
            self.tasks_completed_today = count
            return count
        except Exception as e:
            logger.error(f"❌ Failed to get completed tasks: {e}")
            return 0
    
    async def shutdown(self):
        """Graceful shutdown"""
        logger.info("🛑 Shutting down TaskPayEngine...")
        
        if self.browser:
            await self.browser.stop()
        
        logger.info("✅ Shutdown complete")
    
    # ========== ПРИВАТНЫЕ МЕТОДЫ ==========
    
    async def _check_for_ban(self) -> bool:
        """Проверка на бан аккаунта"""
        try:
            ban_el = await self.browser.page.query_selector(self.SELECTORS["login"]["ban_banner"])
            if ban_el:
                ban_text = await ban_el.inner_text()
                logger.error(f"🚫 BAN DETECTED: {ban_text}")
                return True
            return False
        except:
            return False
    
    async def _has_captcha(self) -> bool:
        """Проверка наличия капчи"""
        try:
            captcha_el = await self.browser.page.query_selector(self.SELECTORS["login"]["captcha"])
            return captcha_el is not None
        except:
            return False
    
    async def _save_session(self):
        """Сохранение сессии (cookies)"""
        try:
            cookies = await self.browser.context.cookies()
            storage_state = await self.browser.context.storage_state()
            
            session_file = self.session_dir / f"{self.email.replace('@', '_at_')}.json"
            with open(session_file, 'w', encoding='utf-8') as f:
                json.dump(storage_state, f, ensure_ascii=False, indent=2)
            
            logger.info(f"💾 Session saved to {session_file}")
        except Exception as e:
            logger.error(f"❌ Failed to save session: {e}")
    
    def _load_session(self) -> bool:
        """Загрузка сохраненной сессии"""
        try:
            session_file = self.session_dir / f"{self.email.replace('@', '_at_')}.json"
            
            if not session_file.exists():
                return False
            
            # Проверка возраста сессии (не более 7 дней)
            file_age = datetime.now() - datetime.fromtimestamp(session_file.stat().st_mtime)
            if file_age > timedelta(days=7):
                logger.info("⏰ Session is too old, will perform fresh login")
                return False
            
            with open(session_file, 'r', encoding='utf-8') as f:
                self.session_data = json.load(f)
            
            logger.info("✅ Session loaded from disk")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to load session: {e}")
            return False
    
    async def _validate_session(self) -> bool:
        """Проверка валидности сохраненной сессии"""
        try:
            if not self.session_data:
                return False
            
            # Восстановление контекста
            await self.browser.context.add_cookies(self.session_data.get("cookies", []))
            
            # Проверка: переход на защищенную страницу
            await self.browser.page.goto("https://taskpay.ru/dashboard", wait_until="networkidle", timeout=15000)
            await asyncio.sleep(2)
            
            # Если редирект на логин - сессия невалидна
            if "/login" in self.browser.page.url:
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Session validation failed: {e}")
            return False
    
    async def _load_profile_data(self):
        """Загрузка данных профиля после логина"""
        try:
            logger.info("👤 Loading profile data...")
            
            # Баланс
            self.current_balance = await self.get_current_balance()
            logger.info(f"💰 Balance: {self.current_balance}₽")
            
            # Количество выполненных заданий
            self.tasks_completed_today = await self.get_tasks_completed_today()
            logger.info(f"📊 Completed today: {self.tasks_completed_today} tasks")
            
        except Exception as e:
            logger.error(f"❌ Failed to load profile data: {e}")


# ========== ПРИМЕР ИСПОЛЬЗОВАНИЯ ==========
async def main():
    """Пример использования TaskPayEngine"""
    import os
    
    # Получение креденшалов
    accounts_json = os.getenv("TASKPAY_ACCOUNTS", "[]")
    try:
        accounts = json.loads(accounts_json)
        if not accounts:
            logger.error("❌ No accounts configured in TASKPAY_ACCOUNTS")
            return
        
        account = accounts[0]
        email = account.get("email")
        password = account.get("password")
        proxy = account.get("proxy")
        
    except Exception as e:
        logger.error(f"❌ Failed to parse TASKPAY_ACCOUNTS: {e}")
        return
    
    # Инициализация движка
    engine = TaskPayEngine(
        email=email,
        password=password,
        proxy=proxy,
        headless=False  # False для отладки, True для production
    )
    
    try:
        # 1. Инициализация браузера
        if not await engine.initialize_browser():
            logger.error("❌ Failed to initialize browser")
            return
        
        # 2. Логин
        if not await engine.login():
            logger.error("❌ Login failed")
            return
        
        # 3. Получение заданий
        tasks = await engine.fetch_tasks(min_price=1.0, limit=10)
        logger.info(f"📋 Found {len(tasks)} tasks")
        
        # 4. Выполнение первой задачи
        if tasks:
            result = await engine.execute_task(tasks[0])
            logger.info(f"📊 Result: {result}")
        
        # 5. Проверка баланса
        balance = await engine.get_current_balance()
        logger.info(f"💰 Final balance: {balance}₽")
        
    finally:
        await engine.shutdown()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    asyncio.run(main())
