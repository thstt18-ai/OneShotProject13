#!/usr/bin/env python3
import asyncio
import os
import sys
import logging
from datetime import datetime
import json

os.makedirs("logs", exist_ok=True)
os.makedirs("screenshots", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f"logs/main_{datetime.now().strftime('%Y-%m-%d')}.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

async def main():
    """РЕАЛЬНЫЙ ЗАПУСК ВСЕЙ СИСТЕМЫ"""
    logger.info("="*52)
    logger.info("🚀 TASKPAY AUTOMATION SYSTEM v10.0")
    logger.info("="*52)

    # Проверка всех секретов
    from utils.secrets_checker import SecretsChecker
    secrets_report = SecretsChecker.check_all()

    # Предупреждения вместо полной остановки
    if not secrets_report['all_ok']:
        logger.warning("⚠️ Некоторые секреты не настроены")
        logger.warning("📝 Система запустится с ограниченным функционалом")
        logger.warning("🔐 Откройте Secrets и добавьте недостающие ключи для полной функциональности")

    # Загрузка аккаунтов и прокси
    from utils.env_loader import get_proxies
    TASKPAY_ACCOUNTS = json.loads(os.getenv('TASKPAY_ACCOUNTS', '[]'))
    PROXIES = get_proxies()  # Автоматическая загрузка из окружения или файла

    if not TASKPAY_ACCOUNTS:
        logger.warning("⚠️ НЕ НАЙДЕНЫ АККАУНТЫ в TASKPAY_ACCOUNTS - система запущена в режиме конфигурации")
        logger.warning("⚠️ Добавьте аккаунты в Secrets и перезапустите систему")
    else:
        logger.info(f"✅ Найдено {len(TASKPAY_ACCOUNTS)} аккаунтов")
        logger.info(f"✅ Найдено {len(PROXIES)} прокси")

    try:
        from utils.redis_queue import RedisQueue
        queue = RedisQueue()
        await queue.log("SYSTEM", "Система запускается...", "admin")
    except Exception as e:
        logger.warning(f"Redis queue init failed: {e}")

    logger.info("📊 Запуск Web Dashboard на порту 5000...")

    try:
        import uvicorn
        from telegram.web_dashboard import app
        from core.worker_manager import WorkerManager
        from core.earning_orchestrator import EarningOrchestrator

        # Создаем компоненты
        from core.worker_manager import WorkerManager
        worker_manager = WorkerManager()
        logger.info("✅ WorkerManager initialized")

        from core.earning_orchestrator import EarningOrchestrator
        earning_orchestrator = EarningOrchestrator(worker_manager)
        logger.info("✅ EarningOrchestrator initialized with WorkerManager")

        # Создаем AI Orchestrator
        from core.ai_orchestrator import AIOrchestrator
        ai_orchestrator = AIOrchestrator(worker_manager)
        logger.info("✅ AIOrchestrator initialized with advanced AI components")

        from telegram.web_dashboard import set_worker_manager
        set_worker_manager(worker_manager)

        config = uvicorn.Config(
            app,
            host="0.0.0.0",
            port=int(os.getenv("PORT", 5000)),
            log_level="info"
        )
        server = uvicorn.Server(config)

        logger.info("🤖 Запуск Telegram Bot...")
        from telegram import bot_main
        bot_main.worker_manager = worker_manager
        bot_main.orchestrator = earning_orchestrator  # НОВОЕ - из рекомендаций

        # Initialize callback handlers with earning_orchestrator
        if hasattr(bot_main, 'init_callback_handlers'):
            bot_main.init_callback_handlers(earning_orchestrator)
            logger.info("✅ CallbackHandlers linked to EarningOrchestrator")
        else:
            logger.warning("⚠️ init_callback_handlers not found in bot_main")

        bot_task = asyncio.create_task(bot_main.start_bot())
        dashboard_task = asyncio.create_task(server.serve())

        repl_slug = os.getenv('REPL_SLUG', 'workspace')
        repl_owner = os.getenv('REPL_OWNER', 'hbbjnkyakr')
        web_url = f"https://{repl_slug}.{repl_owner}.repl.co"

        logger.info("✅ Система готова! Откройте панель управления в браузере")
        logger.info("="*60)
        logger.info(f"🌐 Web Dashboard: {web_url}")
        logger.info(f"🔑 MASTER_KEY: {os.getenv('MASTER_KEY', 'not-set')}")
        logger.info("="*60)
        logger.info("📝 Для доступа к панели:")
        logger.info(f"   1. Откройте: {web_url}")
        logger.info(f"   2. Или с ключом: {web_url}?key={os.getenv('MASTER_KEY', 'not-set')}")
        logger.info("="*60)

        try:
            queue = RedisQueue()
            await queue.log("SYSTEM", "Система готова к работе", "admin")
        except:
            pass

        await asyncio.gather(bot_task, dashboard_task)

    except KeyboardInterrupt:
        logger.info("🛑 Остановка по Ctrl+C")
    except asyncio.CancelledError:
        logger.info("🛑 Задачи отменены")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка запуска: {e}", exc_info=True)
        try:
            queue = RedisQueue()
            await queue.log("ERROR", f"System crash: {e}", "main")
        except:
            pass
        raise

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Система остановлена пользователем")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}", exc_info=True)
        import sys
        sys.exit(1)