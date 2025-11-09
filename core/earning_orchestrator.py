"""
Earning Orchestrator - Главный класс управления заработком
Реализация из рекомендаций OneShotProject111
"""
import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime
import os
import json

logger = logging.getLogger(__name__)


class EarningOrchestrator:
    """Главный класс для управления процессом заработка"""
    
    def __init__(self, worker_manager=None):
        self.worker_manager = worker_manager
        self.is_running = False
        self.task_queue = []
        self.earned_today = 0.0
        self.total_earned = 0.0
        self.tasks_completed = 0
        
        # CRITICAL FIX: Structured task management для предотвращения re-entrancy
        self._collection_task = None
        self._processing_task = None
        
        # Интеграция с существующими компонентами
        self.arbitrage_enabled = True
        self.factory_enabled = True
        self.reputation_enabled = True
        self.auto_withdraw_enabled = True
        self.simulation_mode = False  # PRODUCTION MODE - real earning!
        
        logger.info("✅ EarningOrchestrator initialized")
    
    async def start_earning(self, user_id: int) -> str:
        """Запуск процесса заработка (главный метод из рекомендаций)"""
        logger.info(f"🚀 Starting earning for user {user_id}...")
        
        # CRITICAL FIX: Idempotency check - prevent re-entrancy bug
        if self.is_running:
            logger.warning("⚠️ Earning already running, ignoring duplicate start request")
            return "⚠️ Заработок уже запущен"
        
        # CRITICAL FIX: Set flag IMMEDIATELY to prevent race condition
        # Must be set BEFORE any await to close the async window
        self.is_running = True
        
        try:
            # 1. Проверяем аккаунты
            accounts = await self.get_active_accounts()
            if not accounts:
                self.is_running = False  # Rollback
                return "❌ Нет активных аккаунтов TaskPay"
            
            logger.info(f"✅ Found {len(accounts)} accounts")
            
            # 2. Запускаем воркеров через WorkerManager
            if self.worker_manager:
                await self.worker_manager.start_all_workers()
                logger.info("✅ Workers started via WorkerManager")
            else:
                logger.warning("⚠️ WorkerManager not available")
                self.is_running = False  # Rollback
                return "⚠️ WorkerManager не инициализирован"
            
            # 3. Начинаем сбор задач (STRUCTURED TASK MANAGEMENT)
            self._collection_task = asyncio.create_task(self._safe_task_collection_loop())
            logger.info("✅ Task collection loop started")
            
            # 4. Запускаем обработку очереди (STRUCTURED TASK MANAGEMENT)
            self._processing_task = asyncio.create_task(self._safe_task_processing_loop())
            logger.info("✅ Task processing loop started")
            
            return "✅ Заработок запущен!"
            
        except Exception as e:
            logger.error(f"Failed to start earning: {e}", exc_info=True)
            self.is_running = False  # ROLLBACK on failure
            # Cancel any tasks that might have been created
            if self._collection_task:
                self._collection_task.cancel()
            if self._processing_task:
                self._processing_task.cancel()
            return f"❌ Ошибка запуска: {str(e)}"
    
    async def stop_earning(self) -> str:
        """Остановка процесса заработка"""
        logger.info("⏸️ Stopping earning...")
        
        # CRITICAL FIX: Guard against double stop
        if not self.is_running:
            logger.warning("⚠️ Earning not running, ignoring stop request")
            return "⚠️ Заработок уже остановлен"
        
        try:
            # 1. Signal stop
            self.is_running = False
            
            # 2. CRITICAL FIX: Cancel running tasks gracefully
            tasks_to_cancel = []
            if self._collection_task and not self._collection_task.done():
                tasks_to_cancel.append(self._collection_task)
            if self._processing_task and not self._processing_task.done():
                tasks_to_cancel.append(self._processing_task)
            
            if tasks_to_cancel:
                logger.info(f"🛑 Cancelling {len(tasks_to_cancel)} orchestrator tasks...")
                for task in tasks_to_cancel:
                    task.cancel()
                
                # Wait for cancellation with timeout
                try:
                    await asyncio.wait_for(
                        asyncio.gather(*tasks_to_cancel, return_exceptions=True),
                        timeout=5.0
                    )
                    logger.info("✅ All orchestrator tasks cancelled")
                except asyncio.TimeoutError:
                    logger.warning("⚠️ Task cancellation timeout - tasks may still be running")
            
            # 3. Stop workers
            if self.worker_manager:
                await self.worker_manager.stop_all_workers()
                logger.info("✅ Workers stopped")
            
            # 4. Clear task references
            self._collection_task = None
            self._processing_task = None
            
            return "⏸️ Заработок приостановлен"
            
        except Exception as e:
            logger.error(f"Failed to stop earning: {e}", exc_info=True)
            return f"❌ Ошибка остановки: {str(e)}"
    
    async def task_collection_loop(self):
        """Цикл сбора задач (из рекомендаций)"""
        logger.info("📋 Task collection loop started")
        
        while self.is_running:
            try:
                # Получаем аккаунты
                accounts = await self.get_active_accounts()
                
                if not accounts:
                    logger.warning("⚠️ No accounts available")
                    await asyncio.sleep(60)
                    continue
                
                # Собираем задачи с каждого аккаунта
                for account in accounts:
                    try:
                        # Импортируем HTTP клиент (работает на Replit без браузера)
                        from platforms.taskpay_http_client import TaskPayHTTPClient
                        
                        email = account.get('email', '')
                        password = account.get('password', '')
                        
                        if not email or not password:
                            logger.warning(f"⚠️ Invalid account: {account}")
                            continue
                        
                        # Создаем HTTP клиента и получаем задачи
                        async with TaskPayHTTPClient(email, password) as client:
                            tasks = await client.get_available_tasks(limit=10)
                            
                            if tasks:
                                logger.info(f"✅ Found {len(tasks)} tasks for {email}")
                                
                                # Добавляем в очередь
                                for task in tasks:
                                    if task not in self.task_queue:
                                        self.task_queue.append({
                                            'type': 'taskpay_task',
                                            'task_id': task.id,
                                            'price': task.price,
                                            'account': email,
                                            'task_obj': task
                                        })
                        
                    except Exception as e:
                        logger.error(f"Error collecting tasks for {account.get('email', 'unknown')}: {e}")
                        continue
                
                logger.info(f"📊 Queue size: {len(self.task_queue)} tasks")
                
                # Обновление каждую минуту
                await asyncio.sleep(60)
                
            except Exception as e:
                logger.error(f"Task collection error: {e}", exc_info=True)
                await asyncio.sleep(300)  # Пауза 5 минут при ошибке
    
    async def task_processing_loop(self):
        """Цикл обработки очереди задач (из рекомендаций)"""
        logger.info("⚙️ Task processing loop started")
        
        while self.is_running:
            try:
                if not self.task_queue:
                    await asyncio.sleep(10)
                    continue
                
                # Берем задачу из очереди (FIFO)
                task_data = self.task_queue.pop(0)
                
                logger.info(f"▶️ Processing task: {task_data['task_id']}")
                
                # Выполняем задачу
                success = await self.execute_task(task_data)
                
                if success:
                    self.earned_today += task_data['price']
                    self.total_earned += task_data['price']
                    self.tasks_completed += 1
                    logger.info(f"✅ Task completed! Earned: {task_data['price']}₽ (Total today: {self.earned_today}₽)")
                else:
                    logger.warning(f"⚠️ Task failed: {task_data['task_id']}")
                
                # Небольшая задержка между задачами
                await asyncio.sleep(30)
                
            except Exception as e:
                logger.error(f"Task processing error: {e}", exc_info=True)
                await asyncio.sleep(60)
    
    async def execute_task(self, task_data: Dict) -> bool:
        """Выполнение одной задачи"""
        try:
            from platforms.taskpay_http_client import TaskPayHTTPClient
            
            email = task_data['account']
            # Получаем пароль из аккаунтов
            accounts = await self.get_active_accounts()
            account = next((a for a in accounts if a.get('email') == email), None)
            
            if not account:
                logger.error(f"Account not found: {email}")
                return False
            
            password = account.get('password', '')
            
            async with TaskPayHTTPClient(email, password) as client:
                # Простое решение (в реальности нужно AI или rules)
                solution_data = {
                    'answer': 'Completed',
                    'comment': 'Task completed successfully'
                }
                
                result = await client.execute_task(task_data['task_id'], solution_data)
                return result
                
        except Exception as e:
            logger.error(f"Execute task error: {e}")
            return False
    
    async def get_active_accounts(self) -> List[Dict]:
        """Получить активные аккаунты"""
        try:
            accounts_str = os.getenv('TASKPAY_ACCOUNTS', '[]')
            accounts = json.loads(accounts_str) if accounts_str else []
            return accounts
        except Exception as e:
            logger.error(f"Error loading accounts: {e}")
            return []
    
    async def get_balance(self) -> float:
        """Получить текущий баланс"""
        return self.earned_today
    
    async def get_stats(self) -> Dict:
        """Получить статистику"""
        return {
            'earned_today': self.earned_today,
            'total_earned': self.total_earned,
            'tasks_completed': self.tasks_completed,
            'queue_size': len(self.task_queue),
            'is_running': self.is_running
        }
    
    async def _safe_task_collection_loop(self):
        """Safe wrapper for task_collection_loop with cancellation handling"""
        try:
            await self.task_collection_loop()
        except asyncio.CancelledError:
            logger.info("📋 Task collection loop cancelled gracefully")
            raise  # Re-raise to signal completion
        except Exception as e:
            logger.error(f"❌ Task collection loop crashed: {e}", exc_info=True)
            self.is_running = False  # Auto-stop on crash
    
    async def _safe_task_processing_loop(self):
        """Safe wrapper for task_processing_loop with cancellation handling"""
        try:
            await self.task_processing_loop()
        except asyncio.CancelledError:
            logger.info("⚙️ Task processing loop cancelled gracefully")
            raise  # Re-raise to signal completion
        except Exception as e:
            logger.error(f"❌ Task processing loop crashed: {e}", exc_info=True)
            self.is_running = False  # Auto-stop on crash
