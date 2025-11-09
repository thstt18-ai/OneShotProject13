#!/usr/bin/env python3
import asyncio
import logging
import os
from datetime import datetime
import json
from typing import List

from utils.redis_queue import RedisQueue
from agents.browser_worker import BrowserWorker
from monitoring.ban_guardian import BanGuardian
from telegram.bot_main import start_bot
import uvicorn

os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f"logs/main_{datetime.now().strftime('%Y-%m-%d')}.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

TASKPAY_ACCOUNTS_STR = os.getenv('TASKPAY_ACCOUNTS', '[]')
try:
    TASKPAY_ACCOUNTS = json.loads(TASKPAY_ACCOUNTS_STR)
except json.JSONDecodeError:
    logger.error("Invalid TASKPAY_ACCOUNTS JSON")
    TASKPAY_ACCOUNTS = []

PROXIES = [
    os.getenv('PROXY_MOSCOW'),
    os.getenv('PROXY_SPB')
]
PROXIES = [p for p in PROXIES if p]

async def initialize_system():
    """Инициализация всей системы"""
    logger.info("🔧 Initializing TaskPay Automation System v8.0")
    
    queue = RedisQueue()
    
    if TASKPAY_ACCOUNTS:
        await queue.set("taskpay:accounts:all", json.dumps(TASKPAY_ACCOUNTS))
    
    await queue.set("taskpay:tasks:today:count", "0", ttl=86400)
    await queue.set("taskpay:earnings:today", "0", ttl=86400)
    
    logger.info("✅ System initialized")

async def launch_workers() -> List:
    """Запуск всех воркеров"""
    logger.info(f"👷 Launching {len(TASKPAY_ACCOUNTS)} workers")
    
    if not TASKPAY_ACCOUNTS:
        logger.warning("No accounts configured, skipping workers")
        return []
    
    workers = []
    for idx, account in enumerate(TASKPAY_ACCOUNTS):
        proxy = PROXIES[idx % len(PROXIES)] if PROXIES else None
        
        worker = BrowserWorker(account, proxy)
        task = asyncio.create_task(worker.run_forever())
        workers.append(task)
        
        await asyncio.sleep(10)
    
    return workers

async def launch_guardian():
    """Запуск системы мониторинга"""
    logger.info("👁️  Starting BanGuardian")
    
    if not TASKPAY_ACCOUNTS:
        logger.warning("No accounts configured, skipping guardian")
        return None
    
    guardian = BanGuardian()
    
    for account in TASKPAY_ACCOUNTS:
        asyncio.create_task(guardian.watch_account(account))
    
    return guardian

async def main():
    """Главная функция"""
    try:
        await initialize_system()
        
        workers = await launch_workers()
        
        guardian = await launch_guardian()
        
        bot_task = asyncio.create_task(start_bot())
        
        web_app_port = int(os.getenv("PORT", 5000))
        logger.info(f"🌐 Starting Web Dashboard on port {web_app_port}")
        
        config = uvicorn.Config(
            "telegram.web_dashboard:app",
            host="0.0.0.0",
            port=web_app_port,
            log_level="info",
            access_log=True
        )
        server = uvicorn.Server(config)
        
        logger.info("✅ All systems launched successfully!")
        logger.info(f"📊 Web Dashboard: {os.getenv('REPL_URL', f'http://localhost:{web_app_port}')}")
        
        await server.serve()
        
    except KeyboardInterrupt:
        logger.info("🛑 Shutting down...")
    except Exception as e:
        logger.critical(f"Critical error: {e}", exc_info=True)
    finally:
        logger.info("💾 Saving state...")

if __name__ == "__main__":
    asyncio.run(main())
