
#!/usr/bin/env python3
"""
TaskPay v7.0 - Integrated Orchestrator
Launches all components: Workers, Guardian, Analytics, Web Dashboard, Telegram Bot
"""
import asyncio
import logging
import signal
import sys
import os
import threading
from pathlib import Path

from agents.taskpay_worker import WorkerPool
from monitoring.taskpay_guardian import TaskPayGuardian
from analytics.taskpay_analytics import TaskPayAnalytics
from utils.env_loader import load_repl_config, get_taskpay_accounts
from core.shared_state import get_shared_state

Path('logs').mkdir(exist_ok=True)
Path('data').mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/taskpay_orchestrator.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class TaskPayOrchestrator:
    """Main orchestrator for TaskPay v7.0"""
    
    def __init__(self):
        logger.info("🚀 Initializing TaskPay v7.0 Orchestrator...")
        
        # Load environment
        self.env_config = load_repl_config()
        self.demo_mode = self.env_config['demo_mode']
        
        # Get accounts
        self.accounts = get_taskpay_accounts()
        if not self.accounts:
            self.accounts = [{"email": "demo@demo.com", "password": "demo"}]
            logger.warning("⚠️ No accounts found, using demo account")
        
        # Initialize components
        self.shared_state = get_shared_state()
        self.worker_pool = WorkerPool(self.accounts, demo_mode=self.demo_mode)
        self.guardian = TaskPayGuardian()
        self.analytics = TaskPayAnalytics()
        
        # Для совместимости с веб-панелью
        self.earned_today = 0.0
        self.tasks_completed = 0
        self.is_running = False
        self.mode = "intelligent"
        self.platform_manager = None
        
        # Initialize Telegram Bot
        self.telegram_bot = None
        telegram_token = os.getenv('TELEGRAM_BOT_TOKEN', '')
        
        if telegram_token:
            try:
                from telegram.bot_controller import TelegramBotController
                self.telegram_bot = TelegramBotController()
                if self.telegram_bot.bot and self.telegram_bot.dp:
                    # Связать оркестратор с ботом
                    self.telegram_bot.set_orchestrator(self)
                    logger.info("✅ Telegram Bot initialized and linked")
                else:
                    self.telegram_bot = None
                    logger.warning("⚠️ Telegram Bot failed to initialize")
            except Exception as e:
                logger.error(f"❌ Telegram Bot initialization error: {e}", exc_info=True)
                self.telegram_bot = None
        else:
            logger.info("ℹ️ TELEGRAM_BOT_TOKEN not set - Telegram Bot disabled")
            logger.info("💡 To enable Telegram control, add TELEGRAM_BOT_TOKEN to Secrets")
        
        logger.info(f"✅ Orchestrator initialized (demo_mode={self.demo_mode}, accounts={len(self.accounts)})")
        
        if self.demo_mode:
            logger.warning("="*60)
            logger.warning("⚠️  СИСТЕМА ЗАПУЩЕНА В DEMO РЕЖИМЕ")
            logger.warning("⚠️  Реальные задания НЕ БУДУТ выполняться")
            logger.warning("⚠️  Для PRODUCTION добавьте TASKPAY_ACCOUNTS в Secrets")
            logger.warning("="*60)
        else:
            logger.info("="*60)
            logger.info("✅✅✅ PRODUCTION РЕЖИМ АКТИВЕН ✅✅✅")
            logger.info(f"🚀 Работаем с {len(self.accounts)} реальными аккаунтами")
            logger.info("="*60)
    
    async def start(self):
        """Start all components"""
        logger.info("🔌 Starting all components...")
        self.is_running = True
        
        # Start Web Dashboard in separate thread on port 8080
        logger.info("🌐 Starting Web Dashboard on port 8080...")
        try:
            self._start_dashboard()
            await asyncio.sleep(3)  # Увеличен таймаут
            logger.info("✅ Dashboard started on http://0.0.0.0:8080")
        except Exception as e:
            logger.error(f"⚠️ Dashboard failed to start: {e}")
        
        # Start Telegram Bot polling (if configured)
        if self.telegram_bot and self.telegram_bot.bot:
            try:
                logger.info("🤖 Starting Telegram Bot polling...")
                # Запускаем бота и даем ему время на инициализацию
                await self.telegram_bot.start()
                await asyncio.sleep(3)
                logger.info("✅ Telegram Bot started successfully")
            except Exception as e:
                logger.error(f"❌ Failed to start Telegram Bot: {e}", exc_info=True)
        else:
            logger.info("ℹ️ Telegram Bot disabled (no TELEGRAM_BOT_TOKEN)")
        
        # Start worker pool
        logger.info("👷 Starting worker pool...")
        asyncio.create_task(self.worker_pool.start_all())
        
        # Start guardian monitoring
        logger.info("🛡️ Starting guardian monitoring...")
        asyncio.create_task(self.guardian.watch_all_accounts())
        
        # Start metrics updater
        logger.info("📊 Starting metrics updater...")
        asyncio.create_task(self._update_metrics())
        
        logger.info("\n" + "="*60)
        logger.info("✅ All components started successfully!")
        logger.info("="*60)
        logger.info("🌐 Web Dashboard: http://0.0.0.0:8080")
        logger.info("📱 Open in browser or add to Telegram WebView")
        
        if self.telegram_bot and self.telegram_bot.bot:
            logger.info("🤖 Telegram Bot: Active and polling")
            logger.info("💬 Send /start to your bot to begin")
        else:
            logger.info("💡 To enable Telegram: add TELEGRAM_BOT_TOKEN to Secrets")
        
        logger.info("="*60 + "\n")
        
        # Keep running
        try:
            while self.is_running:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("⏹️ Keyboard interrupt received")
            await self.stop()
    
    def _start_dashboard(self):
        """Start web dashboard in separate thread"""
        try:
            import subprocess
            import time
            
            # Kill any existing process on port 8080
            try:
                subprocess.run(['fuser', '-k', '8080/tcp'], stderr=subprocess.DEVNULL, timeout=2)
                time.sleep(1)
            except:
                pass
            
            from dashboard.app import init_dashboard, run_dashboard
            
            # Initialize dashboard with orchestrator
            init_dashboard(self)
            
            # Run in separate thread with proper host binding
            dashboard_thread = threading.Thread(
                target=lambda: run_dashboard(host="0.0.0.0", port=8080),
                daemon=True,
                name="DashboardThread"
            )
            dashboard_thread.start()
            logger.info("🌐 Web Dashboard thread started on port 8080")
            
            # Wait for dashboard to start
            time.sleep(5)
            
            # Get public URL if available
            repl_slug = os.getenv('REPL_SLUG', '')
            repl_owner = os.getenv('REPL_OWNER', '')
            
            if repl_slug and repl_owner:
                public_url = f"https://{repl_slug}.{repl_owner}.repl.co"
                logger.info(f"✅ Dashboard accessible at {public_url}")
            else:
                logger.info("✅ Dashboard accessible at http://0.0.0.0:8080")
            
        except Exception as e:
            logger.error(f"❌ Failed to start dashboard: {e}", exc_info=True)
            logger.info("⚠️ System will continue without dashboard")
    
    async def _update_metrics(self):
        """Update shared metrics periodically"""
        while self.is_running:
            try:
                # Get stats from worker pool
                stats = self.worker_pool.get_stats()
                
                # Update orchestrator stats for compatibility
                self.earned_today = stats.get("total_earnings", 0.0)
                self.tasks_completed = stats.get("total_tasks_completed", 0)
                
                # Update shared state
                await self.shared_state.update({
                    "balance": stats.get("total_earnings", 0.0),
                    "tasks_completed": stats.get("total_tasks_completed", 0),
                    "active_workers": stats.get("active_workers", 0),
                    "ban_detected": False
                })
                
                await asyncio.sleep(5)
            except Exception as e:
                logger.error(f"❌ Metrics update error: {e}")
                await asyncio.sleep(10)
    
    def get_all_balances(self):
        """Получить балансы (для совместимости с dashboard)"""
        stats = self.worker_pool.get_stats()
        return {
            "TaskPay": stats.get("total_earnings", 0.0)
        }
    
    def get_status(self):
        """Получить статус системы"""
        return {
            "is_running": self.is_running,
            "mode": self.mode,
            "cycle_count": self.tasks_completed
        }
    
    async def stop(self):
        """Stop all components gracefully"""
        logger.info("⏹️ Stopping all components...")
        self.is_running = False
        
        await self.worker_pool.stop_all()
        await self.guardian.stop()
        
        if self.telegram_bot:
            await self.telegram_bot.shutdown()
            logger.info("✅ Telegram Bot stopped")
        
        logger.info("✅ All components stopped")


async def main():
    """Main entry point"""
    logger.info("="*60)
    logger.info("TaskPay v7.0 - Autonomous Earning System")
    logger.info("="*60)
    
    orchestrator = TaskPayOrchestrator()
    
    # Handle signals
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(orchestrator.stop()))
    
    # Start orchestrator
    await orchestrator.start()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Goodbye!")
        sys.exit(0)
