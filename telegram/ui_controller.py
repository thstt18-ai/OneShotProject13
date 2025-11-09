import logging
import asyncio
import os
import time
from collections import defaultdict
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class TelegramUIController:
    """Контроллер UI Telegram Bot v6.6 - полная реализация с middleware (aiogram 3.x)"""
    
    def __init__(self):
        token = os.getenv('TELEGRAM_BOT_TOKEN', '')
        
        if not token:
            logger.warning("⚠️ TELEGRAM_BOT_TOKEN не настроен. Telegram UI отключен.")
            self.bot = None
            self.dp = None
            self.orchestrator = None
            self.handlers = None
            return
        
        try:
            from aiogram import Bot, Dispatcher, Router, F
            from aiogram.fsm.storage.memory import MemoryStorage
            from aiogram.filters import Command
            from aiogram.types import Message, CallbackQuery
            from aiogram.exceptions import TelegramBadRequest
            from telegram.keyboards import TelegramKeyboards
            from telegram.callback_handlers import CallbackHandlers
            from telegram.admin_panel import AdminPanel
            
            self.bot = Bot(token=token)
            storage = MemoryStorage()
            self.dp = Dispatcher(storage=storage)
            self.router = Router()
            
            self.keyboards = TelegramKeyboards()
            self.admin_panel = AdminPanel()
            
            self.orchestrator = None
            self.handlers = None
            
            self.last_interaction: Dict[int, float] = defaultdict(float)
            self.debounce_delay = 0.5
            
            logger.info("✅ TelegramUIController инициализирован (aiogram 3.x)")
            logger.info("⚠️ Handlers будут зарегистрированы после set_orchestrator()")
        except ImportError as e:
            logger.warning(f"⚠️ Ошибка импорта aiogram 3.x: {e}. Telegram UI отключен.")
            self.bot = None
            self.dp = None
            self.orchestrator = None
            self.handlers = None
        except Exception as e:
            logger.error(f"❌ Ошибка инициализации Telegram UI: {e}")
            self.bot = None
            self.dp = None
            self.orchestrator = None
            self.handlers = None
    
    def set_orchestrator(self, orchestrator):
        """Связать с оркестратором и зарегистрировать handlers"""
        if not self.bot:
            return
            
        self.orchestrator = orchestrator
        
        try:
            from telegram.callback_handlers import CallbackHandlers
            self.handlers = CallbackHandlers(self.bot, orchestrator)
            
            self._register_handlers()
            logger.info("🔗 Оркестратор подключен к Telegram UI")
            logger.info("✅ ВСЕ callback handlers зарегистрированы")
        except Exception as e:
            logger.error(f"❌ Ошибка регистрации handlers: {e}")
    
    def _register_handlers(self):
        """Зарегистрировать все handlers"""
        from aiogram import F
        from aiogram.filters import Command
        from aiogram.types import Message, CallbackQuery
        
        @self.dp.message(Command("start"))
        async def cmd_start(message: Message):
            await message.answer(
                "👋 AI Earning Orchestrator v6.6\n\n"
                "Используйте кнопки ниже для управления системой.",
                reply_markup=self.keyboards.get_main_menu()
            )
        
        @self.dp.callback_query(F.data)
        async def handle_callback(callback: CallbackQuery):
            try:
                user_id = callback.from_user.id
                now = time.time()
                
                if now - self.last_interaction[user_id] < self.debounce_delay:
                    await callback.answer("⏳ Подождите немного...", show_alert=False)
                    return
                
                self.last_interaction[user_id] = now
                
                await self.handlers.handle(callback)
                
            except Exception as e:
                logger.error(f"❌ Ошибка обработки callback {callback.data}: {e}", exc_info=True)
                await callback.answer("❌ Произошла ошибка", show_alert=True)
        
        logger.info("✅ Handlers зарегистрированы")
    
    async def start(self):
        """Запуск бота"""
        if not self.bot or not self.dp:
            logger.warning("⚠️ Telegram Bot не настроен, пропускаем запуск")
            return
        
        if not self.handlers:
            logger.warning("⚠️ Handlers не зарегистрированы. Вызовите set_orchestrator() сначала.")
            return
        
        try:
            logger.info("🤖 Запуск Telegram Bot polling...")
            await self.dp.start_polling(self.bot, skip_updates=True)
        except Exception as e:
            logger.error(f"❌ Ошибка запуска Telegram Bot: {e}")
    
    async def notify_admin(self, message: str):
        """Отправить уведомление админу"""
        if not self.bot or not self.admin_panel:
            logger.info(f"📢 [Уведомление админу]: {message}")
            return
        
        try:
            await self.bot.send_message(self.admin_panel.admin_id, message)
            logger.info("✅ Уведомление отправлено админу")
        except Exception as e:
            logger.error(f"❌ Ошибка отправки уведомления: {e}")
            logger.info(f"📢 [Уведомление]: {message}")
# Алиас для обратной совместимости
TelegramBotController = TelegramUIController
