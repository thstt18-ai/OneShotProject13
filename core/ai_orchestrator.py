
"""
AI Orchestrator - Главный ИИ-оркестратор системы
Управляет всеми AI-компонентами и координирует их работу
"""
import asyncio
import logging
import time
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class AIOrchestrator:
    """Главный ИИ-оркестратор системы"""
    
    def __init__(self, worker_manager=None):
        self.worker_manager = worker_manager
        self.is_running = False
        
        # AI компоненты
        from ai.advanced_task_analyzer import AdvancedTaskAIAnalyzer
        from ai.predictive_optimizer import PredictiveTaskOptimizer
        
        self.ai_analyzer = AdvancedTaskAIAnalyzer()
        self.optimizer = PredictiveTaskOptimizer(self.ai_analyzer)
        
        # Очередь задач
        self.task_queue = asyncio.Queue()
        
        # Метрики
        self.ai_metrics = {
            'total_ai_decisions': 0,
            'ai_success_rate': 0.0,
            'tasks_analyzed': 0,
            'tasks_optimized': 0,
            'total_earnings': 0.0,
            'optimization_applied': 0
        }
        
        logger.info("✅ AIOrchestrator initialized")
    
    async def start_ai_earning(self, user_id: int = 0) -> str:
        """Запуск AI-заработка"""
        
        if self.is_running:
            logger.warning("⚠️ AI earning already running")
            return "⚠️ AI-заработок уже запущен"
        
        try:
            self.is_running = True
            
            logger.info("🤖 Starting AI earning system...")
            
            # Запускаем основные циклы
            asyncio.create_task(self._ai_task_collection_loop())
            asyncio.create_task(self._ai_execution_loop())
            asyncio.create_task(self._ai_optimization_loop())
            
            # Запускаем воркеров если доступен WorkerManager
            if self.worker_manager:
                await self.worker_manager.start_all_workers()
                logger.info("✅ Workers started via WorkerManager")
            
            logger.info("✅ AI earning system started")
            return "✅ 🤖 AI-заработок запущен! Система самообучается и оптимизируется."
            
        except Exception as e:
            logger.error(f"Failed to start AI earning: {e}", exc_info=True)
            self.is_running = False
            return f"❌ Ошибка запуска AI: {str(e)}"
    
    async def stop_ai_earning(self) -> str:
        """Остановка AI-заработка"""
        
        if not self.is_running:
            return "⚠️ AI-заработок не запущен"
        
        try:
            self.is_running = False
            
            # Останавливаем воркеров
            if self.worker_manager:
                await self.worker_manager.stop_all_workers()
            
            logger.info("⏸️ AI earning system stopped")
            return "⏸️ AI-заработок остановлен"
            
        except Exception as e:
            logger.error(f"Failed to stop AI earning: {e}")
            return f"❌ Ошибка остановки: {str(e)}"
    
    async def _ai_task_collection_loop(self):
        """AI цикл сбора задач"""
        
        logger.info("📋 AI task collection loop started")
        
        while self.is_running:
            try:
                # Собираем задачи из WorkerManager
                if self.worker_manager and self.worker_manager.accounts:
                    
                    from platforms.taskpay_http_client import TaskPayHTTPClient
                    
                    for idx, account in enumerate(self.worker_manager.accounts[:3]):
                        try:
                            email = account.get('email', '')
                            password = account.get('password', '')
                            
                            if not email or not password:
                                continue
                            
                            # Получаем задачи
                            async with TaskPayHTTPClient(email, password) as client:
                                tasks = await client.get_available_tasks(limit=10)
                                
                                if tasks:
                                    # Преобразуем в dict для AI анализа
                                    task_dicts = [
                                        {
                                            'id': t.id,
                                            'title': t.title,
                                            'description': t.description,
                                            'price': t.price,
                                            'category': t.category,
                                            'difficulty': t.difficulty
                                        }
                                        for t in tasks
                                    ]
                                    
                                    # AI анализирует и выбирает лучшие
                                    best_tasks = await self.optimizer.predict_best_tasks(task_dicts)
                                    
                                    # Добавляем в очередь
                                    for task_data in best_tasks[:5]:
                                        await self.task_queue.put({
                                            'task': task_data['task'],
                                            'analysis': task_data['analysis'],
                                            'score': task_data['score'],
                                            'account': email
                                        })
                                    
                                    self.ai_metrics['tasks_analyzed'] += len(tasks)
                                    self.ai_metrics['tasks_optimized'] += len(best_tasks)
                                    
                                    logger.info(f"🤖 AI collected {len(best_tasks)} optimal tasks from {len(tasks)} available")
                        
                        except Exception as e:
                            logger.error(f"Error collecting tasks for account {idx}: {e}")
                            continue
                
                # Ждем перед следующим сбором
                await asyncio.sleep(120)  # Каждые 2 минуты
                
            except Exception as e:
                logger.error(f"AI task collection error: {e}", exc_info=True)
                await asyncio.sleep(300)
    
    async def _ai_execution_loop(self):
        """AI цикл выполнения задач"""
        
        logger.info("⚙️ AI execution loop started")
        
        while self.is_running:
            try:
                if self.task_queue.empty():
                    await asyncio.sleep(5)
                    continue
                
                # Берем задачу из очереди
                task_data = await self.task_queue.get()
                
                try:
                    # Выполняем через SmartExecutor
                    from platforms.taskpay_http_client import TaskPayHTTPClient
                    from core.smart_executor import SmartTaskExecutor
                    
                    email = task_data['account']
                    
                    # Находим account
                    account = next(
                        (a for a in self.worker_manager.accounts if a.get('email') == email),
                        None
                    )
                    
                    if not account:
                        logger.warning(f"Account not found: {email}")
                        continue
                    
                    password = account.get('password', '')
                    
                    async with TaskPayHTTPClient(email, password) as client:
                        executor = SmartTaskExecutor(client, self.ai_analyzer)
                        
                        result = await executor.execute_task_with_ai(task_data['task'])
                        
                        # Обновляем метрики
                        self.ai_metrics['total_ai_decisions'] += 1
                        
                        if result.get('success'):
                            earnings = result.get('earnings', 0)
                            self.ai_metrics['total_earnings'] += earnings
                            logger.info(f"✅ AI task completed: +{earnings}₽")
                        
                        # Обновляем статистику оптимизатора
                        self.optimizer.update_statistics({
                            'timestamp': time.time(),
                            'task_type': task_data['analysis']['task_type'],
                            'success': result.get('success', False),
                            'earnings': result.get('earnings', 0),
                            'execution_time': result.get('execution_time', 0)
                        })
                        
                        # Пересчитываем success rate
                        if self.ai_metrics['total_ai_decisions'] > 0:
                            successful = sum(
                                1 for t in self.optimizer.execution_history
                                if t.get('success', False)
                            )
                            self.ai_metrics['ai_success_rate'] = (
                                successful / len(self.optimizer.execution_history)
                            )
                
                except Exception as e:
                    logger.error(f"AI task execution error: {e}")
                
                # Небольшая задержка между задачами
                await asyncio.sleep(30)
                
            except Exception as e:
                logger.error(f"AI execution loop error: {e}", exc_info=True)
                await asyncio.sleep(60)
    
    async def _ai_optimization_loop(self):
        """AI цикл автоматической оптимизации"""
        
        logger.info("🔧 AI optimization loop started")
        
        while self.is_running:
            try:
                # Ждем накопления данных
                await asyncio.sleep(1800)  # Каждые 30 минут
                
                if len(self.optimizer.execution_history) < 10:
                    continue
                
                # Генерируем предсказания
                predictions = await self.optimizer.predict_daily_earnings(24)
                
                logger.info(f"📊 AI Predictions: {predictions['total_predicted']}₽ expected in 24h")
                logger.info(f"⏰ Optimal hours: {predictions['optimal_hours']}")
                
                # Получаем сводку производительности
                summary = self.optimizer.get_performance_summary()
                
                logger.info(f"📈 Performance: {summary['overall_success_rate']:.1%} success rate, {summary['total_earnings']}₽ earned")
                
                self.ai_metrics['optimization_applied'] += 1
                
            except Exception as e:
                logger.error(f"AI optimization loop error: {e}", exc_info=True)
                await asyncio.sleep(300)
    
    async def get_ai_stats(self) -> Dict:
        """Получение AI статистики"""
        
        performance = self.optimizer.get_performance_summary()
        analyzer_stats = self.ai_analyzer.get_statistics()
        
        return {
            'ai_metrics': self.ai_metrics,
            'performance': performance,
            'analyzer': analyzer_stats,
            'queue_size': self.task_queue.qsize(),
            'is_running': self.is_running
        }
    
    async def get_predictions(self) -> Dict:
        """Получение AI предсказаний"""
        
        return await self.optimizer.predict_daily_earnings(24)
