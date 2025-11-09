
"""
TaskPay Stealth Browser - Production-Ready
Обход anti-bot защиты с помощью Playwright stealth
"""
import asyncio
import random
import logging
from typing import Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page

logger = logging.getLogger(__name__)

class TaskPayStealthBrowser:
    """Браузер с продвинутым stealth для TaskPay"""
    
    def __init__(self, proxy: Optional[str] = None, headless: bool = False):
        self.proxy = proxy
        self.headless = headless
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.is_ready = False
    
    async def __aenter__(self):
        await self.start()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.stop()
    
    async def start(self):
        """Запуск браузера с stealth режимом"""
        logger.info("🚀 Starting TaskPay stealth browser...")
        
        self.playwright = await async_playwright().start()
        
        # Критичные аргументы для обхода Cloudflare
        browser_args = [
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-dev-shm-usage",
            "--disable-web-security",
            "--disable-features=IsolateOrigins,site-per-process",
            "--disable-blink-features=AutomationControlled",
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        ]
        
        # Запуск браузера
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            args=browser_args,
            proxy={"server": self.proxy} if self.proxy else None
        )
        
        # Создание stealth context
        self.context = await self.browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            timezone_id="Europe/Moscow",
            locale="ru-RU",
            permissions=["geolocation"],
            geolocation={"latitude": 55.751244, "longitude": 37.618423}  # Москва
        )
        
        # Создание страницы
        self.page = await self.context.new_page()
        
        # Критично: отключаем navigator.webdriver и другие anti-bot меры
        await self.page.add_init_script("""
            // 1. Скрыть webdriver
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // 2. Удаление Chrome automation артефактов
            delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
            delete window.cdc_adoQpoasnfa76pfcZLmcfl_Promise;
            delete window.cdc_adoQpoasnfa76pfcZLmcfl_Symbol;
            
            // 3. Переопределение plugins (имитация реального браузера)
            Object.defineProperty(navigator, 'plugins', {
                get: () => [
                    {name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer'},
                    {name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai'},
                    {name: 'Native Client', filename: 'internal-nacl-plugin'}
                ]
            });
            
            // 4. Переопределение languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['ru-RU', 'ru', 'en-US', 'en']
            });
            
            // 5. Имитация permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
            
            // 6. Переопределение chrome runtime (если есть)
            if (window.chrome) {
                window.chrome = {
                    runtime: {}
                };
            }
        """)
        
        logger.info("✅ Stealth browser ready")
        self.is_ready = True
    
    async def stop(self):
        """Graceful shutdown"""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info("🛑 Browser stopped")
    
    async def human_like_delay(self, min_ms: int = 1000, max_ms: int = 3000):
        """Человекоподобная задержка"""
        delay = random.randint(min_ms, max_ms) / 1000.0
        logger.debug(f"⏳ Human delay: {delay:.2f}s")
        await asyncio.sleep(delay)
    
    async def human_like_typing(self, selector: str, text: str, wpm: int = 40):
        """Печать как человек с ошибками и исправлениями"""
        await self.page.click(selector)
        await asyncio.sleep(0.2)
        
        # Скорость печати в мс на символ
        ms_per_char = 60000 / (wpm * 5)  # Среднее слово = 5 букв
        
        for i, char in enumerate(text):
            # 5% вероятность ошибки
            if random.random() < 0.05:
                # Печатаем неправильную букву
                wrong_char = chr(random.randint(97, 122))
                await self.page.keyboard.type(wrong_char)
                await asyncio.sleep(ms_per_char / 1000)
                
                # Backspace
                await self.page.keyboard.press("Backspace")
                await asyncio.sleep(200 / 1000)
            
            # Правильная буква
            await self.page.keyboard.type(char)
            await asyncio.sleep(ms_per_char / 1000)
            
            # Случайная пауза между словами
            if char == " " and random.random() < 0.3:
                await asyncio.sleep(random.randint(500, 1500) / 1000)
    
    async def click_human(self, selector: str, wait_for: str = "networkidle"):
        """Клик с рандомным смещением"""
        # Наведение
        await self.page.hover(selector)
        await asyncio.sleep(random.randint(200, 800) / 1000)
        
        # Клик со смещением
        box = await self.page.locator(selector).bounding_box()
        if box:
            offset_x = random.randint(-5, 5)
            offset_y = random.randint(-5, 5)
            await self.page.mouse.click(
                box['x'] + box['width'] / 2 + offset_x,
                box['y'] + box['height'] / 2 + offset_y
            )
        
        if wait_for:
            await self.page.wait_for_load_state(wait_for)
    
    async def simulate_human_error(self):
        """Случайные ошибки как у человека"""
        error_type = random.choice([
            "misclick", "scroll_up_down", "pause", "back_button"
        ])
        
        if error_type == "misclick":
            # Клик в пустое место
            x = random.randint(100, 1800)
            y = random.randint(100, 1000)
            await self.page.mouse.click(x, y)
            await self.human_like_delay(800, 1500)
            
        elif error_type == "scroll_up_down":
            # Прокрутка вверх-вниз
            for _ in range(random.randint(2, 5)):
                await self.page.mouse.wheel(0, random.randint(-500, 500))
                await self.human_like_delay(300, 600)
                
        elif error_type == "pause":
            # Короткий перерыв
            await self.human_like_delay(5000, 15000)
            
        elif error_type == "back_button":
            # Назад в браузере
            await self.page.go_back()
            await self.human_like_delay(2000, 4000)
        
        logger.debug(f"🎭 Simulated human error: {error_type}")
