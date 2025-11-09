import asyncio
import logging
import os
import json
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class WorkerManager:
    """Управление воркерами для автоматизации TaskPay"""
    
    def __init__(self):
        self.workers: Dict[str, asyncio.Task] = {}
        self.worker_states: Dict[str, str] = {}
        self.accounts = []
        self.proxies = []
        self._running = False
        
        self._load_config()
    
    def _load_config(self):
        """Загрузка конфигурации аккаунтов и прокси"""
        try:
            accounts_json = os.getenv('TASKPAY_ACCOUNTS', '[]')
            self.accounts = json.loads(accounts_json)
            logger.info(f"✅ Загружено {len(self.accounts)} аккаунтов")
        except Exception as e:
            logger.error(f"Ошибка загрузки аккаунтов: {e}")
            self.accounts = []
        
        proxies_moscow = os.getenv('PROXY_MOSCOW', '').split(',')
        proxies_spb = os.getenv('PROXY_SPB', '').split(',')
        self.proxies = [p.strip() for p in proxies_moscow + proxies_spb if p.strip()]
        
        if self.proxies:
            logger.info(f"✅ Загружено {len(self.proxies)} прокси")
    
    async def start_all_workers(self):
        """Запуск всех воркеров"""
        logger.info("🚀 Запуск всех воркеров...")
        self._running = True
        
        if not self.accounts:
            logger.warning("⚠️ Нет аккаунтов для запуска")
            return
        
        for idx, account in enumerate(self.accounts):
            account_id = f"account_{idx}"
            await self.start_worker(account_id, account)
        
        logger.info(f"✅ Запущено {len(self.workers)} воркеров")
    
    async def start_worker(self, account_id: str, account: Optional[Dict] = None):
        """Запуск одного воркера"""
        if account_id in self.workers and not self.workers[account_id].done():
            logger.warning(f"⚠️ Воркер {account_id} уже запущен")
            return
        
        if account is None:
            idx = int(account_id.split('_')[1])
            if idx >= len(self.accounts):
                logger.error(f"❌ Аккаунт {account_id} не найден")
                return
            account = self.accounts[idx]
        
        logger.info(f"▶️ Запуск воркера {account_id}")
        
        self._running = True
        self.worker_states[account_id] = "starting"
        task = asyncio.create_task(self._worker_loop(account_id, account))
        self.workers[account_id] = task
        
        try:
            from utils.redis_queue import RedisQueue
            queue = RedisQueue()
            await queue.log("WORKER", f"Воркер {account_id} запущен", account_id)
        except Exception as e:
            logger.warning(f"Redis log failed: {e}")
    
    async def stop_worker(self, account_id: str):
        """Остановка одного воркера"""
        if account_id not in self.workers:
            logger.warning(f"⚠️ Воркер {account_id} не найден")
            return
        
        logger.info(f"⏸️ Остановка воркера {account_id}")
        
        self.worker_states[account_id] = "stopping"
        task = self.workers[account_id]
        task.cancel()
        
        try:
            await asyncio.wait_for(task, timeout=10.0)
        except asyncio.CancelledError:
            logger.info(f"✅ Воркер {account_id} остановлен")
        except asyncio.TimeoutError:
            logger.warning(f"⚠️ Воркер {account_id} не остановился за 10 секунд")
        except Exception as e:
            logger.error(f"❌ Ошибка остановки воркера {account_id}: {e}")
        
        if account_id in self.workers:
            del self.workers[account_id]
        self.worker_states[account_id] = "stopped"
        
        try:
            from utils.redis_queue import RedisQueue
            queue = RedisQueue()
            await queue.log("WORKER", f"Воркер {account_id} остановлен", account_id)
        except Exception as e:
            logger.warning(f"Redis log failed: {e}")
    
    async def stop_all_workers(self):
        """Остановка всех воркеров"""
        logger.info("🛑 Остановка всех воркеров...")
        self._running = False
        
        worker_ids = list(self.workers.keys())
        for account_id in worker_ids:
            await self.stop_worker(account_id)
        
        logger.info("✅ Все воркеры остановлены")
    
    async def _worker_loop(self, account_id: str, account: Dict):
        """Основной цикл работы воркера"""
        logger.info(f"🔄 Воркер {account_id} начал работу")
        self.worker_states[account_id] = "running"
        
        proxy = self.proxies[hash(account_id) % len(self.proxies)] if self.proxies else None
        
        try:
            from platforms.taskpay_http_client import TaskPayHTTPClient
            from ai.advanced_task_analyzer import AdvancedTaskAIAnalyzer
            from core.smart_executor import SmartTaskExecutor
            from utils.redis_queue import RedisQueue
            queue = RedisQueue()
            
            email = account.get('email', '')
            password = account.get('password', '')
            
            # Инициализируем продвинутые ИИ компоненты
            ai_analyzer = AdvancedTaskAIAnalyzer()
            logger.info(f"🤖 Advanced AI analyzer initialized for {account_id}")
            
            async with TaskPayHTTPClient(email, password, proxy) as client:
                logger.info(f"🌐 HTTP клиент {account_id} запущен")
                
                # Создаем умный исполнитель с ИИ
                smart_executor = SmartTaskExecutor(client, ai_analyzer)
                logger.info(f"🧠 Smart executor initialized for {account_id}")
                
                session = await client.login()
                logged_in = session is not None
                
                if not logged_in:
                    logger.error(f"❌ Не удалось авторизоваться: {account_id}")
                    await queue.log("ERROR", f"Ошибка авторизации {account_id}", account_id)
                    self.worker_states[account_id] = "error"
                    return
                
                logger.info(f"✅ Авторизация успешна: {account_id}")
                await queue.log("SUCCESS", f"Авторизация успешна {account_id}", account_id)
                
                while self._running and account_id in self.workers:
                    try:
                        logger.info(f"📋 [{account_id}] Получение заданий через HTTP...")
                        tasks = await client.get_available_tasks(limit=10)
                        
                        if not tasks:
                            logger.info(f"⏳ [{account_id}] Нет доступных заданий, ожидание...")
                            await queue.log("INFO", f"Нет доступных заданий для {account_id}", account_id)
                            await asyncio.sleep(300)
                            continue
                        
                        logger.info(f"✅ [{account_id}] Найдено {len(tasks)} заданий")
                        await queue.log("INFO", f"Найдено {len(tasks)} заданий для {account_id}", account_id)
                        
                        for task in tasks[:3]:
                            if not self._running or account_id not in self.workers:
                                break
                            
                            task_dict = {
                                'id': task.id,
                                'title': task.title,
                                'description': task.description,
                                'price': task.price,
                                'category': task.category
                            }
                            
                            logger.info(f"🛠 [{account_id}] Начало выполнения: {task.title}")
                            await queue.log("TASK_START", f"Задание: {task.title} (+{task.price}₽)", account_id)
                            
                            # Выполняем через SmartTaskExecutor с ИИ
                            result = await smart_executor.execute_task_with_ai(task_dict)
                            
                            if result.get('success'):
                                earnings = result.get('earnings', task.price)
                                logger.info(f"🏆 [{account_id}] Задание выполнено: +{earnings}₽")
                                await queue.log("SUCCESS", f"Задание выполнено: +{earnings}₽", account_id)
                                
                                # Обновляем метрики
                                await queue.increment_metric("taskpay:balance:total", earnings)
                                await queue.increment_metric("taskpay:earnings:today", earnings)
                                await queue.increment_metric("taskpay:tasks:today:count", 1)
                            else:
                                logger.warning(f"⚠️ [{account_id}] Задание не выполнено: {task.title}")
                                await queue.log("FAILED", f"Задание не выполнено: {task.title}", account_id)
                            
                            delay = 180 + (hash(task.id) % 240)
                            logger.info(f"⏱ [{account_id}] Задержка {delay}с перед следующим заданием")
                            await asyncio.sleep(delay)
                        
                        logger.info(f"💤 [{account_id}] Перерыв между циклами (10 минут)")
                        await asyncio.sleep(600)
                        
                    except Exception as e:
                        logger.error(f"❌ Ошибка в цикле {account_id}: {e}", exc_info=True)
                        await queue.log("ERROR", f"Ошибка в цикле: {str(e)}", account_id)
                        await asyncio.sleep(60)
                        
        except asyncio.CancelledError:
            logger.info(f"🛑 Воркер {account_id} был отменен")
            self.worker_states[account_id] = "stopped"
            # Graceful cleanup
            try:
                if 'client' in locals() and client:
                    logger.info(f"🧹 Закрытие HTTP клиента для {account_id}")
                    await asyncio.wait_for(client.logout(), timeout=5.0)
                    logger.info(f"✅ HTTP клиент {account_id} закрыт успешно")
            except asyncio.TimeoutError:
                logger.warning(f"⚠️ Таймаут закрытия HTTP клиента {account_id}")
            except Exception as cleanup_error:
                logger.warning(f"⚠️ Ошибка закрытия HTTP клиента {account_id}: {cleanup_error}")
            raise
        except Exception as e:
            logger.error(f"❌ Критическая ошибка воркера {account_id}: {e}", exc_info=True)
            self.worker_states[account_id] = "error"
            try:
                from utils.redis_queue import RedisQueue
                queue = RedisQueue()
                await queue.log("ERROR", f"Критическая ошибка: {str(e)}", account_id)
            except Exception as log_err:
                logger.warning(f"Failed to log error to Redis: {log_err}")
            # Cleanup on error
            try:
                if 'client' in locals() and client:
                    await asyncio.wait_for(client.logout(), timeout=5.0)
                    logger.info(f"✅ HTTP клиент {account_id} закрыт после ошибки")
            except asyncio.TimeoutError:
                logger.warning(f"⚠️ Таймаут закрытия HTTP клиента {account_id} после ошибки")
            except Exception as cleanup_err:
                logger.warning(f"⚠️ Не удалось закрыть HTTP клиент {account_id}: {cleanup_err}")
    
    def get_worker_status(self) -> Dict:
        """Получение статуса всех воркеров"""
        return {
            "total_workers": len(self.workers),
            "running": sum(1 for s in self.worker_states.values() if s == "running"),
            "stopped": sum(1 for s in self.worker_states.values() if s == "stopped"),
            "error": sum(1 for s in self.worker_states.values() if s == "error"),
            "workers": {
                account_id: {
                    "status": self.worker_states.get(account_id, "unknown"),
                    "running": not task.done() if task else False
                }
                for account_id, task in self.workers.items()
            }
        }
    
    async def get_earnings_stats(self) -> Dict:
        """Получение статистики заработка"""
        try:
            from utils.redis_queue import RedisQueue
            queue = RedisQueue()
            
            total_balance = float(await queue.get("taskpay:balance:total") or 0)
            today_earnings = float(await queue.get("taskpay:earnings:today") or 0)
            tasks_count = int(await queue.get("taskpay:tasks:today:count") or 0)
            
            return {
                "total_balance": total_balance,
                "today_earnings": today_earnings,
                "tasks_today": tasks_count,
                "accounts": len(self.accounts)
            }
        except Exception as e:
            logger.error(f"Ошибка получения статистики: {e}")
            return {
                "total_balance": 0,
                "today_earnings": 0,
                "tasks_today": 0,
                "accounts": 0
            }
