import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

API_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
ADMIN_ID = int(os.getenv('TELEGRAM_ADMIN_ID', '0'))

# Construct proper HTTPS URL for Replit
REPL_SLUG = os.getenv('REPL_SLUG', 'workspace')
REPL_OWNER = os.getenv('REPL_OWNER', 'hbbjnkyakr')
WEB_APP_URL = f"https://{REPL_SLUG}.{REPL_OWNER}.repl.co"

MASTER_KEY = os.getenv('MASTER_KEY', 'default-key')

bot = None
dp = None
callback_handlers = None
worker_manager = None
orchestrator = None  # Add orchestrator reference

if API_TOKEN and API_TOKEN != 'YOUR_BOT_TOKEN':
    try:
        bot = Bot(token=API_TOKEN)
        dp = Dispatcher()
        logger.info(f"✅ Telegram bot initialized. ADMIN_ID: {ADMIN_ID}")
    except Exception as e:
        logger.warning(f"Failed to initialize bot: {e}")
        bot = None
        dp = None
else:
    logger.warning("TELEGRAM_BOT_TOKEN not configured, bot disabled")

worker_tasks = []

def get_main_menu() -> InlineKeyboardMarkup:
    """Главное меню с Web App кнопкой"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="📊 Открыть панель управления",
                web_app=WebAppInfo(url=f"{WEB_APP_URL}?key={MASTER_KEY}")
            )
        ],
        [
            InlineKeyboardButton(text="▶️ СТАРТ ВОРКЕРОВ", callback_data="start_workers"),
            InlineKeyboardButton(text="⏸️ СТОП ВОРКЕРОВ", callback_data="stop_workers")
        ],
        [
            InlineKeyboardButton(text="💰 Баланс", callback_data="balance"),
            InlineKeyboardButton(text="📋 Задачи", callback_data="tasks")
        ],
        [
            InlineKeyboardButton(text="🔍 Проверить бан", callback_data="check_ban"),
            InlineKeyboardButton(text="🚨 Аварийная Стоп", callback_data="emergency_stop")
        ]
    ])

async def cmd_start(message: types.Message):
    """Стартовая команда"""
    welcome_text = """
🚀 **TaskPay Automation Bot v8.0**

Это бот для автоматического заработка на TaskPay.ru через браузерную эмуляцию.

**Функции:**
• 📊 Веб-панель управления (открыть кнопкой ниже)
• 💰 Просмотр баланса в реальном времени
• 📋 Доступные задания
• 🔍 Мониторинг бан-статуса
• 🚨 Аварийная остановка

**Безопасность:**
• Stealth browser
• Human-like behavior
• Proxy rotation
• Auto warmup
    """
    
    if ADMIN_ID > 0 and message.from_user.id != ADMIN_ID:
        logger.warning(f"❌ Неавторизованный доступ от user_id: {message.from_user.id}, требуется: {ADMIN_ID}")
        await message.answer("❌ Доступ запрещен")
        return
    
    logger.info(f"✅ Авторизованный доступ user_id: {message.from_user.id}")
    
    # Используем клавиатуру из MainKeyboards
    try:
        from telegram.keyboards import MainKeyboards
        keyboards = MainKeyboards()
        await message.answer(welcome_text, reply_markup=keyboards.main_menu(), parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Ошибка создания меню: {e}")
        await message.answer(welcome_text, reply_markup=get_main_menu(), parse_mode="Markdown")

async def check_balance(callback: types.CallbackQuery):
    """Проверка баланса через inline"""
    await callback.answer("⏳ Загрузка...")
    
    try:
        from utils.redis_queue import RedisQueue
        queue = RedisQueue()
        balance = await queue.get("taskpay:balance:total") or "0"
        
        text = f"""
💰 **Текущий баланс:** {float(balance):.2f}₽
⏰ **Обновлено:** {datetime.now().strftime('%H:%M:%S')}
        """
        await callback.message.answer(text, reply_markup=get_main_menu(), parse_mode="Markdown")
        
    except Exception as e:
        logger.error(f"Balance check error: {e}")
        await callback.message.answer("❌ Ошибка при проверке баланса")

async def emergency_stop_callback(callback: types.CallbackQuery):
    """Аварийная остановка"""
    global worker_manager
    
    await callback.answer("🚨 Активация...", show_alert=True)
    
    try:
        if worker_manager is not None:
            await worker_manager.stop_all_workers()
        
        from utils.redis_queue import RedisQueue
        queue = RedisQueue()
        await queue.log("EMERGENCY", "Emergency stop активирован", "admin")
        
        await callback.message.answer(
            "✅ Emergency stop активирован! Все воркеры остановлены.",
            reply_markup=get_main_menu()
        )
        if bot and ADMIN_ID > 0:
            await bot.send_message(ADMIN_ID, f"🚨 Emergency stop triggered by {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Emergency stop error: {e}")
        await callback.message.answer("❌ Ошибка активации emergency stop")

async def check_ban_status(callback: types.CallbackQuery):
    """Проверка статуса бана"""
    await callback.answer("⏳ Проверка...", show_alert=False)
    
    try:
        from monitoring.ban_guardian import BanGuardian
        
        guardian = BanGuardian()
        is_banned = await guardian.check_all_accounts()
        
        if is_banned:
            await callback.message.answer(
                "🚨 **ОБНАРУЖЕН БАН!**\n\nСистема автоматически остановлена.",
                reply_markup=get_main_menu(),
                parse_mode="Markdown"
            )
        else:
            await callback.message.answer(
                "✅ Все аккаунты в норме. Бан не обнаружен.",
                reply_markup=get_main_menu()
            )
    except Exception as e:
        logger.error(f"Ban check error: {e}")
        await callback.message.answer("❌ Ошибка проверки бана")

async def show_tasks(callback: types.CallbackQuery):
    """Показать статистику задач"""
    await callback.answer("⏳ Загрузка...")
    
    try:
        from utils.redis_queue import RedisQueue
        queue = RedisQueue()
        
        tasks_today = await queue.get("taskpay:tasks:today:count") or "0"
        earnings_today = await queue.get("taskpay:earnings:today") or "0"
        
        text = f"""
📋 **Статистика за сегодня:**
• Выполнено заданий: {tasks_today}
• Заработано: {float(earnings_today):.2f}₽
⏰ **Обновлено:** {datetime.now().strftime('%H:%M:%S')}
        """
        await callback.message.answer(text, reply_markup=get_main_menu(), parse_mode="Markdown")
        
    except Exception as e:
        logger.error(f"Tasks check error: {e}")
        await callback.message.answer("❌ Ошибка при получении статистики")

async def start_workers_callback(callback: types.CallbackQuery):
    """РЕАЛЬНЫЙ СТАРТ ВОРКЕРОВ"""
    global worker_manager
    
    await callback.answer("⏳ Запускаю воркеры...")
    
    try:
        if worker_manager is None:
            from core.worker_manager import WorkerManager
            worker_manager = WorkerManager()
        
        await worker_manager.start_all_workers()
        
        status = worker_manager.get_worker_status()
        
        await callback.message.answer(
            f"✅ **ВОРКЕРЫ ЗАПУЩЕНЫ**\n\n"
            f"• Активных воркеров: {status['running']}\n"
            f"• Аккаунтов: {status['total_workers']}\n\n"
            f"Ожидайте первые результаты через 2-3 минуты.",
            parse_mode="Markdown"
        )
        await callback.message.answer("📊 Нажмите 'ОТКРЫТЬ ПАНЕЛЬ' для мониторинга", reply_markup=get_main_menu())
        
    except Exception as e:
        logger.error(f"❌ Ошибка старта: {e}", exc_info=True)
        await callback.message.answer(f"❌ **ОШИБКА СТАРТА**\n```\n{e}\n```", parse_mode="Markdown")

async def stop_workers_callback(callback: types.CallbackQuery):
    """РЕАЛЬНАЯ ОСТАНОВКА ВОРКЕРОВ"""
    global worker_manager
    
    await callback.answer("⏳ Останавливаю...")
    
    try:
        if worker_manager is None:
            await callback.message.answer("⚠️ Воркеры не запущены", reply_markup=get_main_menu())
            return
        
        await worker_manager.stop_all_workers()
        
        await callback.message.answer("⏸️ **ВОРКЕРЫ ОСТАНОВЛЕНЫ**", reply_markup=get_main_menu(), parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Stop workers error: {e}")
        await callback.message.answer("❌ Ошибка остановки воркеров")

async def launch_all_workers():
    """Запуск всех воркеров"""
    global worker_tasks
    
    import json
    accounts = json.loads(os.getenv('TASKPAY_ACCOUNTS', '[]'))
    proxies_moscow = os.getenv('PROXY_MOSCOW', '').split(',')
    proxies_spb = os.getenv('PROXY_SPB', '').split(',')
    proxies = [p for p in proxies_moscow + proxies_spb if p]
    
    if not accounts:
        logger.error("❌ Нет аккаунтов для запуска")
        return
    
    logger.info(f"🚀 Запуск {len(accounts)} воркеров...")
    
    from agents.browser_worker import BrowserWorker
    
    for idx, account in enumerate(accounts):
        proxy = proxies[idx % len(proxies)] if proxies else None
        worker = BrowserWorker(account, proxy)
        task = asyncio.create_task(worker.run_forever())
        worker_tasks.append(task)
    
    logger.info(f"✅ Запущено {len(worker_tasks)} воркеров")

async def handle_all_callbacks(callback: types.CallbackQuery):
    """Универсальный обработчик всех callback через CallbackHandlers"""
    global callback_handlers
    
    # Проверка прав доступа
    if ADMIN_ID > 0 and callback.from_user.id != ADMIN_ID:
        try:
            await callback.answer("❌ Доступ запрещен", show_alert=True)
        except Exception as e:
            logger.debug(f"Failed to answer unauthorized callback: {e}")
        return
    
    if callback_handlers is None:
        logger.error("Callback handlers not initialized")
        try:
            await callback.answer("⚠️ Обработчики не инициализированы")
        except Exception as e:
            logger.debug(f"Failed to answer callback: {e}")
        return
    
    # Передаем в CallbackHandlers
    try:
        await callback_handlers.handle(callback)
    except asyncio.CancelledError:
        logger.warning(f"Callback {callback.data} cancelled")
        raise
    except Exception as e:
        logger.error(f"❌ Ошибка обработки callback {callback.data}: {e}", exc_info=True)
        try:
            if "query is too old" not in str(e).lower():
                await callback.answer("❌ Ошибка обработки")
        except Exception as answer_error:
            logger.debug(f"Failed to send error answer: {answer_error}")

async def send_admin_alert(message: str):
    """Отправка алерта админу"""
    if bot is None or ADMIN_ID == 0:
        logger.warning(f"Cannot send alert (bot disabled): {message}")
        return
    
    try:
        await bot.send_message(ADMIN_ID, message, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Failed to send admin alert: {e}")

def register_handlers():
    """Регистрация обработчиков"""
    global callback_handlers
    
    if dp is None:
        return
    
    # Регистрация команд
    dp.message.register(cmd_start, Command("start"))
    
    # Базовые callback из bot_main
    dp.callback_query.register(start_workers_callback, F.data == "start_workers")
    dp.callback_query.register(stop_workers_callback, F.data == "stop_workers")
    dp.callback_query.register(check_balance, F.data == "balance")
    dp.callback_query.register(emergency_stop_callback, F.data == "emergency_stop")
    dp.callback_query.register(check_ban_status, F.data == "check_ban")
    dp.callback_query.register(show_tasks, F.data == "tasks")
    
    # Регистрация универсального обработчика для остальных callback
    dp.callback_query.register(handle_all_callbacks)
    
    logger.info("✅ Handlers registered")

def init_callback_handlers(orch=None):
    """Initialize CallbackHandlers with orchestrator (может быть WorkerManager или Orchestrator)"""
    global callback_handlers, orchestrator
    
    try:
        orchestrator = orch
        from telegram.callback_handlers import CallbackHandlers
        callback_handlers = CallbackHandlers(bot, orchestrator)
        
        # Логируем тип переданного orchestrator для отладки
        orch_type = type(orch).__name__ if orch else 'None'
        logger.info(f"✅ CallbackHandlers инициализирован с {orch_type}")
    except Exception as e:
        logger.error(f"❌ Error initializing CallbackHandlers: {e}")
        callback_handlers = None

async def start_bot():
    """Запуск бота"""
    if bot is None or dp is None:
        logger.warning("Telegram bot is disabled (no token configured)")
        while True:
            await asyncio.sleep(3600)
        return
    
    register_handlers()
    logger.info(f"🤖 Starting Telegram Bot with Web App: {WEB_APP_URL}")
    
    try:
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Bot polling error: {e}")
        while True:
            await asyncio.sleep(3600)

if __name__ == '__main__':
    asyncio.run(start_bot())
