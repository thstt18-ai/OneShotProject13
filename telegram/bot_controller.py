import logging
import asyncio
import os
from typing import Optional

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage

from telegram.callback_handlers import CallbackHandlers
from telegram.accounts_manager import TaskPayAccountsManager
from telegram.chat_controller import ChatController

logger = logging.getLogger(__name__)


class TelegramBotController:
    """Контроллер Telegram Bot v6.5 - полная интеграция с оркестратором"""

    def __init__(self):
        token = os.getenv('TELEGRAM_BOT_TOKEN', '')

        if not token:
            logger.warning("⚠️ TELEGRAM_BOT_TOKEN не настроен. Telegram Bot отключен.")
            self.bot = None
            self.dp = None
            self.orchestrator = None
            return

        try:
            self.bot = Bot(token=token)
            storage = MemoryStorage()
            self.dp = Dispatcher(storage=storage)
            self.router = Router()

            from telegram.keyboards import MainKeyboards
            self.keyboards = MainKeyboards()
            self.callback_handlers = None
            self.chat_controller = ChatController()
            self.orchestrator = None

            # Регистрация базовых команд
            self._register_handlers()

            logger.info("✅ TelegramBotController инициализирован (aiogram 3.x)")
        except ImportError as e:
            logger.warning(f"⚠️ Ошибка импорта aiogram: {e}. Telegram Bot отключен.")
            self.bot = None
            self.dp = None
            self.orchestrator = None
        except Exception as e:
            logger.error(f"❌ Ошибка инициализации Telegram Bot: {e}")
            self.bot = None
            self.dp = None
            self.orchestrator = None

    def _register_handlers(self):
        """Регистрация обработчиков команд и callback"""
        # Команды
        self.router.message.register(self._handle_start, Command(commands=['start']))
        self.router.message.register(self._handle_help, Command(commands=['help']))
        self.router.message.register(self._handle_balance, Command(commands=['balance']))
        self.router.message.register(self._handle_report, Command(commands=['report']))
        self.router.message.register(self._handle_dashboard, Command(commands=['dashboard']))
        self.router.message.register(self._handle_accounts, Command(commands=['accounts']))

        # Callback handlers будут зарегистрированы после создания
        self.router.callback_query.register(self._handle_callback)

        # Регистрация роутера в диспетчере
        self.dp.include_router(self.router)

        logger.info("✅ Обработчики зарегистрированы")

    async def _handle_callback(self, callback: CallbackQuery):
        """Обработка всех callback запросов"""
        logger.info(f"🔘 Получен callback: {callback.data} от пользователя {callback.from_user.id}")

        try:
            if self.callback_handlers:
                try:
                    # Handle callback without blocking
                    await self.callback_handlers.handle(callback)
                    logger.info(f"✅ Callback {callback.data} обработан успешно")
                except Exception as e:
                    logger.error(f"❌ Ошибка обработки callback {callback.data}: {e}", exc_info=True)
                    try:
                        await callback.answer("❌ Произошла ошибка", show_alert=True)
                    except: pass
            else:
                logger.warning("⚠️ CallbackHandlers не инициализирован")
                await callback.answer("⚠️ Система инициализируется...", show_alert=True)
        except Exception as e:
            logger.error(f"❌ Критическая ошибка в _handle_callback: {e}", exc_info=True)
            try:
                await callback.answer("❌ Ошибка", show_alert=True)
            except: pass

    def set_orchestrator(self, orchestrator):
        """Связать с оркестратором (поддерживает EarningOrchestrator и TaskPayOrchestrator)"""
        if not orchestrator:
            logger.error("❌ Попытка установить пустой orchestrator!")
            return

        self.orchestrator = orchestrator
        logger.info(f"🔗 Оркестратор подключен к Telegram Bot (тип: {type(orchestrator).__name__})")

        # Создать CallbackHandlers ПОСЛЕ получения оркестратора
        try:
            # from telegram.callback_handlers import CallbackHandlers # Уже импортировано выше
            self.callback_handlers = CallbackHandlers(self.bot, self.orchestrator)
            logger.info("✅ CallbackHandlers успешно инициализирован")
            logger.info("✅ Метод handle() доступен")

            # Initialize accounts manager
            self.accounts_manager = TaskPayAccountsManager(self)
            logger.info("✅ TaskPay Accounts Manager registered")
        except Exception as e:
            logger.error(f"❌ Ошибка создания CallbackHandlers или AccountsManager: {e}", exc_info=True)
            self.callback_handlers = None
            self.accounts_manager = None

        logger.info("✅ Telegram Bot fully initialized and linked to orchestrator")


    async def _handle_start(self, message: Message):
        """Обработка команды /start"""
        user_id = message.from_user.id
        username = message.from_user.username or "Пользователь"

        logger.info(f"👤 /start от {username} (ID: {user_id})")

        from telegram.keyboards import MainKeyboards
        keyboards = MainKeyboards()

        # Определить тип оркестратора
        system_version = "TaskPay v7.0" if type(self.orchestrator).__name__ == "TaskPayOrchestrator" else "AI Earning System v6.6"

        welcome_text = (
            f"👋 Привет, {username}!\n\n"
            f"🤖 <b>{system_version}</b>\n\n"
            f"✅ Система инициализирована\n"
            f"💰 Готова к заработку\n\n"
            f"Используйте кнопки ниже для управления:"
        )

        await message.answer(
            welcome_text,
            parse_mode="HTML",
            reply_markup=keyboards.main_menu()
        )

    async def _handle_help(self, message: Message):
        """Обработка команды /help"""
        help_text = (
            "📖 <b>Команды бота:</b>\n\n"
            "/start - Главное меню\n"
            "/balance - Показать балансы\n"
            "/accounts - Управление аккаунтами\n"
            "/report - Отчет за сегодня\n"
            "/dashboard - Веб-дашборд\n"
            "/help - Это сообщение\n\n"
            "💡 Используйте кнопки для навигации"
        )

        await message.answer(help_text, parse_mode="HTML")

    async def _handle_dashboard(self, message: Message):
        """Открыть веб-дашборд"""
        # Get Replit URL
        repl_slug = os.getenv('REPL_SLUG', '')
        repl_owner = os.getenv('REPL_OWNER', '')

        # Формируем полный URL дашборда
        if repl_slug and repl_owner:
            dashboard_url = f"https://{repl_slug}.{repl_owner}.repl.co"
            status = "✅ Доступен онлайн"
        else:
            dashboard_url = "http://0.0.0.0:8080"
            status = "⚠️ Локальный режим"

        # Кнопка для открытия в браузере
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="🌐 Открыть Web Dashboard",
                url=dashboard_url
            )]
        ])

        await message.answer(
            "📊 <b>TaskPay Web Dashboard v7.0</b>\n\n"
            "🌐 Веб-панель управления системой:\n"
            "• Реальная статистика в реальном времени\n"
            "• Графики заработка\n"
            "• Управление воркерами\n"
            "• Мониторинг заданий\n\n"
            f"📍 URL: <code>{dashboard_url}</code>\n"
            f"📡 Статус: {status}\n\n"
            "👆 Нажмите кнопку ниже для открытия",
            parse_mode="HTML",
            reply_markup=keyboard
        )

    async def _handle_accounts(self, message: Message):
        """Управление аккаунтами TaskPay"""
        import json

        # Читаем текущие аккаунты из Secrets
        accounts_str = os.getenv('TASKPAY_ACCOUNTS', '[]')
        try:
            accounts = json.loads(accounts_str)
        except:
            accounts = []

        if not accounts:
            text = (
                "📋 <b>TaskPay Аккаунты</b>\n\n"
                "❌ Нет настроенных аккаунтов\n\n"
                "📝 <b>Инструкция по добавлению:</b>\n\n"
                "1. Откройте раздел 🔐 <b>Secrets</b> в Replit\n"
                "2. Добавьте ключ: <code>TASKPAY_ACCOUNTS</code>\n"
                "3. Значение (JSON):\n"
                "<code>[{\"email\":\"your@email.com\",\"password\":\"your_password\"}]</code>\n\n"
                "Для нескольких аккаунтов:\n"
                "<code>[{\"email\":\"email1@mail.com\",\"password\":\"pass1\"},{\"email\":\"email2@mail.com\",\"password\":\"pass2\"}]</code>\n\n"
                "4. Перезапустите систему (Stop → Run)"
            )
        else:
            text = f"📋 <b>TaskPay Аккаунты ({len(accounts)})</b>\n\n"
            for i, acc in enumerate(accounts, 1):
                email = acc.get('email', 'unknown')
                masked_email = f"{email[:3]}***@{email.split('@')[1] if '@' in email else '***'}"
                text += f"{i}. {masked_email}\n"

            text += (
                "\n📝 <b>Для редактирования:</b>\n"
                "1. Откройте 🔐 Secrets\n"
                "2. Найдите TASKPAY_ACCOUNTS\n"
                "3. Измените JSON\n"
                "4. Перезапустите систему"
            )

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔐 Открыть Secrets", callback_data="open_secrets")],
            [InlineKeyboardButton(text="🔄 Обновить список", callback_data="refresh_accounts")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
        ])

        await message.answer(text, parse_mode="HTML", reply_markup=keyboard)

    async def _handle_balance(self, message: Message):
        """Обработчик команды /balance"""
        if not self.orchestrator:
            await message.answer("⚠️ Система не инициализирована")
            return

        # Поддержка разных типов оркестраторов
        if hasattr(self.orchestrator, 'worker_pool'):
            # TaskPayOrchestrator
            stats = self.orchestrator.worker_pool.get_stats()
            balance = stats.get("total_earnings", 0.0)
            tasks = stats.get("total_tasks_completed", 0)

            text = (
                f"💰 <b>TaskPay Баланс</b>\n\n"
                f"Заработано: <b>{balance:.2f}₽</b>\n"
                f"Заданий выполнено: <b>{tasks}</b>\n"
                f"Активных воркеров: <b>{stats.get('active_workers', 0)}</b>\n\n"
                f"Режим: {'DEMO' if self.orchestrator.demo_mode else 'PRODUCTION'}"
            )
        else:
            # EarningOrchestrator
            balance = self.orchestrator.earned_today
            total = getattr(self.orchestrator, 'total_earned', 0)

            text = (
                f"💰 <b>Баланс</b>\n\n"
                f"Сегодня: <b>{balance:.2f}₽</b>\n"
                f"Всего: <b>{total:.2f}₽</b>\n\n"
                f"Доступно для вывода: <b>{balance:.2f}₽</b>"
            )

        keyboard = self.keyboards.balance_menu()
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

    async def _handle_report(self, message: Message):
        """Обработчик команды /report"""
        if not self.orchestrator:
            await message.answer("⚠️ Система не инициализирована")
            return

        # Получение статистики
        agents_count = len(getattr(self.orchestrator, 'agents', []))
        tasks_done = getattr(self.orchestrator, 'tasks_completed', 0)
        earned = self.orchestrator.earned_today

        text = (
            f"📊 <b>Краткий отчёт</b>\n\n"
            f"🤖 Активных агентов: <b>{agents_count}</b>\n"
            f"✅ Выполнено заданий: <b>{tasks_done}</b>\n"
            f"💰 Заработано сегодня: <b>{earned:.2f}₽</b>\n\n"
            f"Для подробной статистики используйте кнопку '📊 Статистика'"
        )

        keyboard = self.keyboards.main_menu()
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

    async def start(self):
        """Запуск бота"""
        if not self.bot or not self.dp:
            logger.warning("⚠️ Telegram Bot not configured, skipping")
            return

        try:
            logger.info("🤖 Starting Telegram Bot polling...")

            # Удалить pending updates перед запуском
            try:
                await self.bot.delete_webhook(drop_pending_updates=True)
                logger.info("✅ Webhook deleted, starting fresh")
            except Exception as webhook_error:
                logger.warning(f"⚠️ Could not delete webhook: {webhook_error}")

            # Запуск polling (НЕ в фоновой задаче, а синхронно)
            # Это позволит await в start() дождаться полной инициализации
            logger.info("✅ Telegram Bot polling started successfully")
            logger.info("📱 Open your bot in Telegram and send /start")

            # Отправить уведомление админу о запуске
            try:
                await self.send_notification(
                    "🚀 <b>TaskPay v7.0 Started!</b>\n\n"
                    "✅ All systems operational\n"
                    "💰 Ready to earn\n\n"
                    "Send /start to begin"
                )
            except Exception as notify_error:
                logger.debug(f"Could not send startup notification: {notify_error}")

            # Теперь запускаем polling в фоне
            asyncio.create_task(self._run_polling())

        except Exception as e:
            logger.error(f"❌ Failed to start Telegram Bot: {e}", exc_info=True)

    async def _run_polling(self):
        """Внутренний метод для запуска polling"""
        try:
            logger.info("🔄 Polling loop started...")
            await self.dp.start_polling(self.bot, skip_updates=True)
        except asyncio.CancelledError:
            logger.info("⏹️ Polling stopped (cancelled)")
        except Exception as e:
            logger.error(f"❌ Polling error: {e}", exc_info=True)

    async def send_notification(self, message: str):
        """Отправить уведомление админу"""
        if not self.bot:
            logger.info(f"📢 [Уведомление]: {message}")
            return

        try:
            admin_id = os.getenv('TELEGRAM_ADMIN_ID')
            if admin_id:
                await self.bot.send_message(int(admin_id), message, parse_mode="HTML")
                logger.info("✅ Уведомление отправлено админу")
            else:
                logger.info(f"📢 [Уведомление]: {message}")
        except Exception as e:
            logger.error(f"❌ Ошибка отправки уведомления: {e}")

    def get_stats(self):
        """Получить статистику для отображения в боте"""
        if not self.orchestrator:
            return {
                "balance": 0.0,
                "tasks": 0,
                "workers": 0,
                "status": "offline"
            }

        try:
            stats = self.orchestrator.worker_pool.get_stats()
            return {
                "balance": stats.get("total_earnings", 0.0),
                "tasks": stats.get("total_tasks_completed", 0),
                "workers": stats.get("active_workers", 0),
                "status": "running" if self.orchestrator.is_running else "stopped"
            }
        except Exception as e:
            logger.error(f"❌ Ошибка получения статистики: {e}")
            return {
                "balance": 0.0,
                "tasks": 0,
                "workers": 0,
                "status": "error"
            }

    async def shutdown(self):
        """Остановка бота"""
        if self.bot:
            try:
                await self.bot.session.close()
                logger.info("✅ Telegram Bot остановлен")
            except Exception as e:
                logger.error(f"❌ Ошибка остановки бота: {e}")