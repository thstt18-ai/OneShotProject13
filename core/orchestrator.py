import asyncio
import logging
import json
import random
from datetime import datetime
from typing import Dict, Optional
import yaml

from core.platform_manager import PlatformManager
from core.task_analyzer import TaskAnalyzer
from core.executor import Executor
from core.payment_handler import PaymentHandler
from crypto.wallet_manager import CryptoWalletManager
from ml.optimizer import MLOptimizer
from ml.predictor import IncomePredictor
from analytics.income_tracker import IncomeTracker
from agents.arbitrage_agent import ArbitrageAgent
from agents.reputation_agent import ReputationAgent
from agents.account_factory import AccountFactory
from automation.proxy_manager import ProxyManager
from automation.fingerprint_manager import FingerprintManager
from automation.browser_controller import BrowserController
from ml.pricing_tracker import PricingTracker
from core.platform_switcher import PlatformSwitcher
from core.safety_monitor import SafetyMonitor
from core.action_logger import action_logger, ActionType

logger = logging.getLogger(__name__)

class EarningOrchestrator:
    """Центральный оркестратор системы v6.6 с Dependency Injection"""

    def __init__(self):
        logger.info("🚀 Инициализация Earning Orchestrator v6.6...")

        # Загрузить конфигурацию
        self.load_config()

        # Словарь для всех менеджеров (Dependency Injection)
        self._managers = {}

        # Базовые переменные
        self.is_running = False
        self.mode = 'intelligent'
        self.cycle_count = 0
        self.earned_today = 0.0
        self.tasks_completed = 0
        self.current_mode = 'intelligent'
        self.simulation_mode = True  # По умолчанию симуляция включена
        self.running = False # Переменная для цикла run
        self.start_time = None
        self.error_count = 0
        self.max_errors = 10
        self.last_error_time = None
        self.cycle_interval = 600 # По умолчанию 10 минут
        
        # Дополнительные атрибуты для совместимости с UI
        self.total_earned = 0.0
        self.auto_withdraw_enabled = True
        self.uptime = 'N/A'
        self.arbitrage_enabled = True
        self.factory_enabled = True
        self.reputation_enabled = True

        # Флаг инициализации
        self._initialized = False

        logger.info("✅ Earning Orchestrator создан (требует вызова initialize())")

    async def initialize(self):
        """Асинхронная инициализация всех компонентов"""
        if self._initialized:
            logger.warning("⚠️ Orchestrator уже инициализирован")
            return

        logger.info("🔧 Начало асинхронной инициализации компонентов...")

        try:
            # Логирование старта системы
            await action_logger.log_action(
                ActionType.SYSTEM_START,
                {"description": "Инициализация AI Earning System v6.6"},
                success=True
            )
        except Exception as e:
            logger.warning(f"Failed to log system start: {e}")

        # ===== ШАГ 1: Базовые модули (без зависимостей) =====
        logger.info("📦 Шаг 1/6: Инициализация базовых модулей...")

        try:
            self._managers['platform_manager'] = PlatformManager()
            self.platform_manager = self._managers['platform_manager']

            self._managers['task_analyzer'] = TaskAnalyzer()
            self.task_analyzer = self._managers['task_analyzer']

            self._managers['executor'] = Executor()
            self.executor = self._managers['executor']

            self._managers['wallet_manager'] = CryptoWalletManager()
            self.wallet_manager = self._managers['wallet_manager']

            self._managers['ml_optimizer'] = MLOptimizer()
            self.ml_optimizer = self._managers['ml_optimizer']

            self._managers['income_predictor'] = IncomePredictor()
            self.income_predictor = self._managers['income_predictor']

            self._managers['income_tracker'] = IncomeTracker()
            self.income_tracker = self._managers['income_tracker']

            logger.info("✅ Базовые модули инициализированы")

            # ===== ШАГ 2: Модули с зависимостями =====
            logger.info("🔗 Шаг 2/6: Инициализация зависимых модулей...")

            self._managers['payment_handler'] = PaymentHandler()
            self.payment_handler = self._managers['payment_handler']

            # Настроить зависимости payment_handler
            self.payment_handler.set_dependencies(
                wallet_manager=self.wallet_manager,
                p2p_connector=None,
                tx_handler=None,
                notification_service=None
            )

            logger.info("✅ Зависимые модули инициализированы")

            # ===== ШАГ 3: AI и Content Generator =====
            logger.info("🧠 Шаг 3/6: Инициализация AI модулей...")

            from ai.content_generator import ContentGenerator
            self._managers['content_generator'] = ContentGenerator()
            self.content_generator = self._managers['content_generator']

            logger.info("✅ AI модули инициализированы")

            # ===== ШАГ 4: Агенты (зависят от модулей и AI) =====
            logger.info("🤖 Шаг 4/6: Инициализация агентов...")

            # Arbitrage Agent
            self._managers['arbitrage_agent'] = ArbitrageAgent(
                platform_manager=self.platform_manager,
                task_analyzer=self.task_analyzer,
                executor=self.executor,
                content_generator=self.content_generator
            )
            self.arbitrage_agent = self._managers['arbitrage_agent']
            self.arbitrage_agent.enable()

            # Product Factory Agent
            from agents.product_factory_agent import ProductFactoryAgent
            self._managers['product_factory_agent'] = ProductFactoryAgent(
                content_generator=self.content_generator
            )
            self.product_factory_agent = self._managers['product_factory_agent']
            self.product_factory_agent.enable()

            # Reputation Agent
            self._managers['reputation_agent'] = ReputationAgent(
                content_generator=self.content_generator
            )
            self.reputation_agent = self._managers['reputation_agent']
            self.reputation_agent.enable()

            logger.info("✅ Агенты инициализированы")

            # ===== ШАГ 5: Вспомогательные модули =====
            logger.info("⚙️ Шаг 5/6: Инициализация вспомогательных модулей...")

            # TaskPay Client (Real или Demo режим)
            from platforms.taskpay_client import TaskPayRealClient
            import os
            
            taskpay_email = os.getenv('TASKPAY_EMAIL', 'demo@example.com')
            taskpay_password = os.getenv('TASKPAY_PASSWORD', 'demo_password')
            demo_mode = os.getenv('TASKPAY_DEMO_MODE', 'true').lower() == 'true'
            taskpay_proxy = os.getenv('TASKPAY_PROXY', None)
            
            self._managers['taskpay_client'] = TaskPayRealClient(
                email=taskpay_email,
                password=taskpay_password,
                proxy=taskpay_proxy,
                demo_mode=demo_mode
            )
            self.taskpay_client = self._managers['taskpay_client']
            
            mode_label = "DEMO" if demo_mode else "PRODUCTION"
            logger.info(f"✅ TaskPay Client инициализирован ({mode_label} режим)")
            
            # Автологин если production режим
            if not demo_mode:
                logger.info("🔐 Attempting TaskPay login...")
                try:
                    await self.taskpay_client.login()
                    logger.info(f"✅ TaskPay login successful! Balance: {self.taskpay_client.session.balance}₽")
                except Exception as e:
                    logger.error(f"❌ TaskPay login failed: {e}")
                    logger.warning("⚠️ Continuing without TaskPay connection")

            # Account Factory
            from agents.account_factory import AccountFactory
            from automation.proxy_manager import ProxyManager
            from automation.fingerprint_manager import FingerprintManager
            from automation.browser_controller import BrowserController
            import os

            captcha_api_key = os.getenv('TWOCAPTCHA_API_KEY', '')
            self._managers['account_factory'] = AccountFactory(captcha_api_key=captcha_api_key)
            self.account_factory = self._managers['account_factory']

            # Связать Account Factory с модулями
            proxy_manager = ProxyManager()
            fingerprint_manager = FingerprintManager()
            browser_controller = BrowserController(use_stealth=True)

            self.account_factory.set_dependencies(
                proxy_manager=proxy_manager,
                fingerprint_manager=fingerprint_manager,
                browser_controller=browser_controller
            )

            # Pricing Tracker & Platform Switcher
            from ml.pricing_tracker import PricingTracker
            from core.platform_switcher import PlatformSwitcher

            self._managers['pricing_tracker'] = PricingTracker(
                platform_manager=self.platform_manager,
                task_analyzer=self.task_analyzer
            )
            self.pricing_tracker = self._managers['pricing_tracker']

            self._managers['platform_switcher'] = PlatformSwitcher(
                pricing_tracker=self.pricing_tracker,
                orchestrator=self
            )
            self.platform_switcher = self._managers['platform_switcher']

            # Safety Monitor
            from core.safety_monitor import SafetyMonitor

            self._managers['safety_monitor'] = SafetyMonitor(
                orchestrator=self,
                telegram_bot=None  # Будет установлен позже
            )
            self.safety_monitor = self._managers['safety_monitor']

            logger.info("✅ Вспомогательные модули инициализированы")

            # ===== ШАГ 6: Task Queue и Workers =====
            logger.info("📋 Шаг 6/6: Инициализация Task Queue...")

            queue_config = self.settings.get('task_queue', {})
            self.task_queue_enabled = queue_config.get('enable_queue', False)

            if self.task_queue_enabled:
                from core.task_queue import TaskQueue, Worker

                self._managers['task_queue'] = TaskQueue(
                    redis_url=queue_config.get('redis_url', 'redis://localhost:6379'),
                    task_timeout=queue_config.get('task_timeout', 300)
                )
                self.task_queue = self._managers['task_queue']

                # Регистрация обработчиков задач
                task_handlers = {
                    'product_generation': self.product_factory_agent._execute_product_generation,
                    'arbitrage_execution': self.arbitrage_agent._execute_arbitrage_task
                }

                # Создание воркеров
                max_workers = queue_config.get('max_workers', 3)
                self.workers = []

                for i in range(max_workers):
                    worker = Worker(
                        worker_id=f"worker_{i+1}",
                        task_queue=self.task_queue,
                        task_handlers=task_handlers,
                        max_workers=max_workers
                    )
                    self.workers.append(worker)

                # Подключить очереди к агентам
                self.product_factory_agent.set_task_queue(self.task_queue)
                self.arbitrage_agent.set_task_queue(self.task_queue)

                logger.info(f"✅ TaskQueue инициализирована с {max_workers} воркерами")
            else:
                self.task_queue = None
                self.workers = []
                logger.info("⚠️ TaskQueue отключена")

            # Установить флаг инициализации
            self._initialized = True

            logger.info("✅ Earning Orchestrator v6.6 полностью инициализирован!")
            logger.info(f"📊 Инициализировано компонентов: {len(self._managers)}")

        except Exception as e:
            logger.error(f"❌ Критическая ошибка при инициализации: {e}", exc_info=True)
            self._initialized = False
            # Логирование ошибки инициализации
            await action_logger.log_action(
                ActionType.SYSTEM_ERROR,
                {"description": "Критическая ошибка при инициализации Orchestrator", "error": str(e)},
                success=False
            )
            raise

    def load_config(self):
        """Загрузка конфигурации с fallback на defaults"""
        default_settings = {
            'daily_target_rub': 3000,
            'mode': 'intelligent',
            'cycle_delay_seconds': 600,
            'max_tasks_per_cycle': 5,
            'enable_auto_withdraw': True,
            'task_queue': {
                'enable_queue': False,
                'redis_url': 'redis://localhost:6379',
                'task_timeout': 300,
                'max_workers': 3
            }
        }

        try:
            with open('config/settings.json', 'r', encoding='utf-8') as f:
                self.settings = json.load(f)
                logger.info("✅ Конфигурация загружена из config/settings.json")
        except FileNotFoundError:
            logger.warning("⚠️ config/settings.json не найден, используются defaults")
            self.settings = default_settings
        except json.JSONDecodeError as e:
            logger.error(f"❌ Ошибка парсинга config/settings.json: {e}, используются defaults")
            self.settings = default_settings
        except Exception as e:
            logger.error(f"❌ Неожиданная ошибка при загрузке конфига: {e}, используются defaults")
            self.settings = default_settings

        # Установка интервала цикла из конфига
        self.cycle_interval = self.settings.get('cycle_delay_seconds', 600)


    def set_mode(self, mode: str):
        """Установить режим работы"""
        if mode in ['intelligent', 'schedule', 'emergency']:
            old_mode = self.mode
            self.mode = mode
            logger.info(f"🔧 Режим изменен на: {mode}")
        else:
            logger.warning(f"⚠️ Неизвестный режим: {mode}")

    def get_mode(self) -> str:
        """Получить текущий режим"""
        return self.mode

    def get_all_balances(self) -> Dict[str, float]:
        """Получить балансы всех платформ"""
        return self.platform_manager.get_all_balances()

    def start_system(self):
        """Запустить систему"""
        self.is_running = True
        logger.info("✅ Система запущена")


    def stop_system(self):
        """Остановить систему"""
        self.is_running = False
        logger.info("🛑 Система остановлена")


    def get_status(self) -> Dict:
        """Получить статус системы"""
        status = {
            'is_running': self.is_running,
            'mode': self.mode,
            'cycle_count': self.cycle_count,
            'earned_today': self.earned_today,
            'daily_target': self.settings.get('daily_target_rub', 3000),
            'simulation_mode': self.simulation_mode, # Добавлен статус симуляции
            'error_count': self.error_count,
            'last_error_time': self.last_error_time.isoformat() if self.last_error_time else None
        }

        # Добавить статус очереди
        if self.task_queue_enabled and self.task_queue:
            status['task_queue'] = self.get_queue_status()

        return status

    def get_queue_status(self) -> Dict:
        """Получить статус очереди задач"""
        if not self.task_queue:
            return {'enabled': False}

        queue_stats = self.task_queue.get_stats()

        # Статус воркеров
        workers_status = []
        for worker in self.workers:
            workers_status.append(worker.get_status())

        return {
            'enabled': True,
            'stats': queue_stats,
            'workers': workers_status
        }

    async def _execute_cycle(self):
        """Выполнение основной логики одного цикла"""
        if not self._initialized:
            logger.warning("⚠️ Orchestrator не инициализирован, пропуск цикла")
            await asyncio.sleep(30)
            return
        
        self.cycle_count += 1
        logger.info(f"\n{'='*60}")
        logger.info(f"🔄 ЦИКЛ #{self.cycle_count} | Режим: {self.mode} | Симуляция: {self.simulation_mode}")
        logger.info(f"{'='*60}")

        if self.mode == 'intelligent' and self.ml_optimizer and not self.ml_optimizer.should_work_now():
            logger.info("🛑 Smart Pause активирована")
            await asyncio.sleep(300)
            return

        balances = self.platform_manager.get_all_balances()
        logger.info(f"💰 Балансы: {balances}")

        all_tasks = self.platform_manager.scan_tasks()
        logger.info(f"📊 Найдено заданий: {len(all_tasks)}")

        profitable_tasks = self.task_analyzer.filter_tasks(all_tasks, max_tasks=self.settings.get('max_tasks_per_cycle', 5))
        logger.info(f"🎯 Отобрано {len(profitable_tasks)} лучших заданий")

        for task in profitable_tasks:
            try:
                # Проверка режима симуляции
                if self.simulation_mode:
                    result = {'success': True, 'message': 'Симуляция выполнения задания'}
                    logger.info(f"🚀 Симуляция выполнения задания: {task.get('id')}")
                    await action_logger.log_action(ActionType.TASK_EXECUTION, {"task_id": task.get('id'), "simulation": True}, success=True)
                else:
                    result = await self.executor.execute(task)
                    await action_logger.log_action(ActionType.TASK_EXECUTION, {"task_id": task.get('id'), "platform": task.get('platform'), "type": task.get('type')}, success=result.get('success'))


                if result.get('success'):
                    amount = task.get('price', 0)
                    self.earned_today += amount
                    self.tasks_completed += 1

                    # Отправить задание и обновить баланс
                    task_id = task.get('id', 'unknown')
                    if not self.simulation_mode:
                        self.platform_manager.submit_task(task_id, result)

                    self.income_tracker.log_earning(
                        task['platform'],
                        amount,
                        task.get('type', 'unknown')
                    )

                    self.income_predictor.add_earning_record(
                        task['platform'],
                        amount,
                        datetime.now().hour
                    )
            except Exception as e:
                logger.error(f"❌ Ошибка выполнения задания {task.get('id')}: {e}", exc_info=True)
                await action_logger.log_action(ActionType.TASK_EXECUTION, {"task_id": task.get('id'), "error": str(e)}, success=False)


        # TaskPay - получение и выполнение заданий (каждый цикл если не demo)
        if hasattr(self, 'taskpay_client') and self.taskpay_client and not self.taskpay_client.demo_mode:
            logger.info("💼 TaskPay: проверка новых заданий...")
            try:
                taskpay_tasks = await self.taskpay_client.get_available_tasks(limit=5)
                
                if taskpay_tasks:
                    # Сортируем по доходности
                    taskpay_tasks.sort(key=lambda t: t.profit_per_hour, reverse=True)
                    
                    # Выполняем топ-3 самых доходных
                    for tp_task in taskpay_tasks[:3]:
                        try:
                            logger.info(f"📋 TaskPay задание: {tp_task.title} ({tp_task.price}₽)")
                            
                            # Генерация решения (заглушка, позже AI)
                            solution = {}
                            
                            # Выполнение
                            success = await self.taskpay_client.execute_task(tp_task.id, solution)
                            
                            if success:
                                self.earned_today += tp_task.price
                                self.tasks_completed += 1
                                logger.info(f"✅ TaskPay: +{tp_task.price}₽")
                                
                                # Логирование в трекер
                                self.income_tracker.log_earning('TaskPay', tp_task.price, 'real_task')
                            
                            # Задержка между заданиями
                            await asyncio.sleep(random.randint(60, 180))
                            
                        except Exception as tp_error:
                            logger.error(f"❌ Ошибка TaskPay задания: {tp_error}")
                            continue
                else:
                    logger.info("ℹ️ TaskPay: нет доступных заданий")
                    
            except Exception as e:
                logger.error(f"❌ Ошибка работы с TaskPay: {e}")
        
        # Арбитражное сканирование (каждый 3-й цикл)
        if self.arbitrage_agent.enabled and self.cycle_count % 3 == 0:
            logger.info("🔍 Запуск арбитражного сканирования...")
            arbitrage_opportunities = await self.arbitrage_agent.scan_for_duplicates()
            await action_logger.log_action(ActionType.ARBITRAGE_SCAN, {"opportunities_found": len(arbitrage_opportunities)}, success=True)


            for opportunity in arbitrage_opportunities[:self.arbitrage_agent.max_active_chains]:
                try:
                    # Проверка режима симуляции для арбитража
                    if self.simulation_mode:
                        arb_result = {'success': True, 'earnings': opportunity.get('potential_profit', 0) * 0.5, 'message': 'Симуляция арбитража'}
                        logger.info(f"🚀 Симуляция арбитража: {opportunity.get('id')}")
                        await action_logger.log_action(ActionType.ARBITRAGE_EXECUTION, {"opportunity_id": opportunity.get('id'), "simulation": True}, success=True)

                    else:
                        arb_result = await self.arbitrage_agent.execute_arbitrage(opportunity)
                        await action_logger.log_action(ActionType.ARBITRAGE_EXECUTION, {"opportunity_id": opportunity.get('id'), "success": arb_result.get('success')}, success=arb_result.get('success'))


                    if arb_result.get('success'):
                        self.earned_today += arb_result.get('earnings', 0)
                        self.tasks_completed += 1 # Считаем арбитраж как выполненное задание
                        logger.info(f"💰 Арбитраж: +{arb_result.get('earnings', 0)}₽")
                except Exception as e:
                    logger.error(f"❌ Ошибка выполнения арбитража {opportunity.get('id')}: {e}", exc_info=True)
                    await action_logger.log_action(ActionType.ARBITRAGE_EXECUTION, {"opportunity_id": opportunity.get('id'), "error": str(e)}, success=False)


        # Проверка балансов и автовывод
        balances = self.platform_manager.get_all_balances()
        for platform, balance in balances.items():
            if balance > 0 and self.settings.get('enable_auto_withdraw', True):
                try:
                    # Проверка режима симуляции для вывода
                    if self.simulation_mode:
                        logger.info(f"🚀 Симуляция вывода {balance}₽ с {platform}")
                        await action_logger.log_action(ActionType.WITHDRAWAL, {"platform": platform, "amount": balance, "simulation": True}, success=True)

                    else:
                        withdrawal_result = self.payment_handler.check_and_withdraw(platform, balance)
                        await action_logger.log_action(ActionType.WITHDRAWAL, {"platform": platform, "amount": balance, "status": withdrawal_result.get('status')}, success=withdrawal_result.get('status') == 'success')

                        if withdrawal_result.get('status') == 'success':
                            # Обнулить баланс на платформе
                            self.platform_manager.withdraw_funds(platform, balance)
                            logger.info(f"💸 Выведено {balance}₽ с {platform}")
                except Exception as e:
                    logger.error(f"❌ Ошибка при выводе средств с {platform}: {e}", exc_info=True)
                    await action_logger.log_action(ActionType.WITHDRAWAL, {"platform": platform, "amount": balance, "error": str(e)}, success=False)


        # Управление репутацией - ПОЛНАЯ РЕАЛИЗАЦИЯ ВСЕХ 16 ЗАДАЧ
        if hasattr(self, 'reputation_agent') and self.reputation_agent and self.reputation_agent.enabled:
            try:
                if self.simulation_mode:
                    logger.info("🚀 Симуляция управления репутацией")
                    await action_logger.log_action(ActionType.REPUTATION_MANAGEMENT, {"simulation": True}, success=True)
                else:
                    # Проверка наличия метода run_cycle
                    if hasattr(self.reputation_agent, 'run_cycle'):
                        await self.reputation_agent.run_cycle()
                    else:
                        logger.warning("ReputationAgent has no run_cycle method")
                    
                    # Получить полную статистику
                    rep_stats = self.reputation_agent.get_stats()
                    full_stats = self.reputation_agent.get_full_statistics()
                    
                    logger.info(f"💬 Репутация: сообщений {rep_stats['total_messages']}, автоответов {rep_stats['auto_replies']}, споров {rep_stats['disputes_resolved']}")
                    
                    # ЗАДАЧА 3: Уведомления о новых чатах через Telegram (только новые непрочитанные)
                    if rep_stats['unread_count'] > 0:
                        try:
                            from telegram.chat_controller import ChatController
                            chat_ctrl = ChatController(self.reputation_agent)
                            
                            # Отправить уведомления только о новых сообщениях (ограничить 3 на цикл)
                            new_messages = [msg for msg in self.reputation_agent.unread_messages if not msg.get('notified', False)][:3]
                            
                            for msg in new_messages:
                                if hasattr(self, 'safety_monitor') and self.safety_monitor and self.safety_monitor.telegram_bot:
                                    await chat_ctrl.send_chat_notification(msg, self.safety_monitor.telegram_bot.bot)
                                    msg['notified'] = True  # Пометить как уведомленное
                                    await asyncio.sleep(3)  # Задержка между уведомлениями
                            
                            if new_messages:
                                logger.info(f"✅ Отправлено {len(new_messages)} уведомлений о новых чатах")
                                
                        except Exception as notify_err:
                            logger.warning(f"⚠️ Не удалось отправить уведомление о чате: {notify_err}")
                    
                    # ЗАДАЧА 13: Критические уведомления о падении рейтинга (каждые 10 циклов)
                    if self.cycle_count % 10 == 0 and hasattr(self.reputation_agent, '_critical_issues'):
                        critical_issues = self.reputation_agent._critical_issues
                        
                        if critical_issues and hasattr(self, 'safety_monitor') and self.safety_monitor and self.safety_monitor.telegram_bot:
                            try:
                                trends = await self.reputation_agent.analyze_reputation_trends()
                                
                                message = "📉 <b>КРИТИЧЕСКИЕ ПРОБЛЕМЫ С РЕПУТАЦИЕЙ</b>\n\n"
                                for issue in critical_issues[:5]:  # Максимум 5 проблем
                                    message += f"• {issue}\n"
                                
                                message += f"\n📊 Средний рейтинг: {trends['avg_rating']:.2f}\n"
                                message += f"🎯 Тренд: {trends['overall_trend']}\n"
                                message += f"⚠️ Платформ ниже 4.5: {full_stats['rating_stats']['platforms_below_4_5']}"
                                
                                await self.reputation_agent.send_critical_notification(
                                    message,
                                    self.safety_monitor.telegram_bot.bot
                                )
                                
                                logger.info(f"🚨 Отправлено критическое уведомление о репутации ({len(critical_issues)} проблем)")
                                
                            except Exception as alert_err:
                                logger.error(f"❌ Ошибка отправки критического алерта: {alert_err}")
                    
                    # ЗАДАЧА 16: Логирование полной статистики
                    await action_logger.log_action(ActionType.REPUTATION_MANAGEMENT, {
                        "total_messages": rep_stats['total_messages'],
                        "auto_replies": rep_stats['auto_replies'],
                        "unread": rep_stats['unread_count'],
                        "disputes": rep_stats['disputes_resolved'],
                        "reviews_collected": rep_stats['reviews_collected'],
                        "bans_appealed": rep_stats['bans_appealed'],
                        "avg_response_time": rep_stats['avg_response_time'],
                        "avg_rating": full_stats['rating_stats']['avg_rating'],
                        "platforms_above_target": full_stats['rating_stats']['platforms_above_target'],
                        "platforms_below_4_5": full_stats['rating_stats']['platforms_below_4_5'],
                        "response_rate": full_stats['efficiency_stats']['response_rate'],
                        "active_chats": full_stats['chat_stats']['active_chats']
                    }, success=True)

            except Exception as e:
                logger.error(f"❌ Ошибка в управлении репутацией: {e}", exc_info=True)
                await action_logger.log_action(ActionType.REPUTATION_MANAGEMENT, {"error": str(e)}, success=False)


        # Product Factory - анализ трендов и создание продуктов (каждый 20-й цикл)
        if self.product_factory_agent.enabled and self.cycle_count % 20 == 0:
            logger.info("🏭 Product Factory: анализ трендов...")
            try:
                if self.simulation_mode:
                    logger.info("🚀 Симуляция анализа трендов")
                    trends = [{'keyword': 'Симуляция товара', 'source': 'sim'}]
                    await action_logger.log_action(ActionType.PRODUCT_FACTORY_TREND_ANALYSIS, {"simulation": True}, success=True)

                else:
                    trends = await self.product_factory_agent.analyze_trends()
                    await action_logger.log_action(ActionType.PRODUCT_FACTORY_TREND_ANALYSIS, {"trends_found": len(trends)}, success=True)


                if len(self.product_factory_agent.active_products) < self.product_factory_agent.max_active_products:
                    logger.info("🏭 Product Factory: создание нового продукта...")
                    if trends:
                        best_trend = trends[0]
                        if self.simulation_mode:
                            product_result = {'success': True, 'product': {'id': 'sim_prod_1', 'title': f"Симуляция: {best_trend['keyword']}"}}
                            logger.info(f"🚀 Симуляция создания продукта: {product_result['product']['title']}")
                            await action_logger.log_action(ActionType.PRODUCT_FACTORY_CREATE_PRODUCT, {"simulation": True, "trend": best_trend['keyword']}, success=True)

                        else:
                            product_result = await self.product_factory_agent.create_product(
                                product_type='excel',
                                title=f"Шаблон: {best_trend['keyword']}"
                            )
                            await action_logger.log_action(ActionType.PRODUCT_FACTORY_CREATE_PRODUCT, {"product_title": product_result.get('product', {}).get('title'), "success": product_result.get('success')}, success=product_result.get('success'))


                        if product_result.get('success'):
                            product = product_result['product']
                            logger.info(f"✅ Продукт создан: {product['title']}")

                            if self.simulation_mode:
                                publish_result = {'success': True, 'message': 'Симуляция публикации'}
                                logger.info(f"🚀 Симуляция публикации продукта")
                                await action_logger.log_action(ActionType.PRODUCT_FACTORY_PUBLISH_PRODUCT, {"product_id": product['id'], "simulation": True}, success=True)

                            else:
                                publish_result = await self.product_factory_agent.publish_product(product['id'])
                                await action_logger.log_action(ActionType.PRODUCT_FACTORY_PUBLISH_PRODUCT, {"product_id": product['id'], "success": publish_result.get('success')}, success=publish_result.get('success'))


                            if publish_result.get('success'):
                                logger.info(f"📤 Продукт опубликован на маркетплейсе")
            except Exception as e:
                logger.error(f"❌ Ошибка в Product Factory: {e}", exc_info=True)
                await action_logger.log_action(ActionType.PRODUCT_FACTORY, {"error": str(e)}, success=False)


        # Обновление метрик доходности (каждый 10-й цикл)
        if self.cycle_count % 10 == 0:
            try:
                if not self.simulation_mode:
                    await self.pricing_tracker.collect_all_metrics()
                    self.pricing_tracker.build_heatmap()
                    await action_logger.log_action(ActionType.METRICS_UPDATE, {"pricing_tracker": True, "heatmap": True}, success=True)


                    # Проверка возможности переключения
                    if self.platform_switcher.auto_switching_enabled:
                        await self.platform_switcher.analyze_and_switch_platforms()
                        await action_logger.log_action(ActionType.PLATFORM_SWITCHING, {"auto_switching": True}, success=True)

                else:
                    logger.info("🚀 Симуляция обновления метрик доходности")
                    await action_logger.log_action(ActionType.METRICS_UPDATE, {"simulation": True}, success=True)

            except Exception as e:
                logger.error(f"❌ Ошибка при обновлении метрик: {e}", exc_info=True)
                await action_logger.log_action(ActionType.METRICS_UPDATE, {"error": str(e)}, success=False)


        logger.info(f"✅ Цикл #{self.cycle_count} завершен")
        logger.info(f"💰 Заработано сегодня: {self.earned_today:.2f}₽")
        logger.info(f"📈 Всего выполнено задач: {self.tasks_completed}")

    async def health_check(self):
        """Проверка здоровья всех компонентов системы"""
        max_retries = 3
        retry_delay = 5

        while self.is_running:
            try:
                await asyncio.sleep(30)  # Проверка каждые 30 секунд

                # Проверка PlatformManager
                if self.platform_manager:
                    try:
                        balances = self.platform_manager.get_all_balances()
                        logger.debug(f"✅ Health check: PlatformManager OK (balances: {len(balances)})")
                        await action_logger.log_action(ActionType.HEALTH_CHECK, {"component": "PlatformManager", "status": "OK"}, success=True)

                    except Exception as e:
                        logger.error(f"⚠️ Health check: PlatformManager failed - {e}")
                        await action_logger.log_action(ActionType.HEALTH_CHECK, {"component": "PlatformManager", "status": "Error", "details": str(e)}, success=False)

                        for attempt in range(max_retries):
                            await asyncio.sleep(retry_delay * (2 ** attempt))
                            try:
                                self.platform_manager = PlatformManager()
                                logger.info(f"✅ PlatformManager переинициализирован (попытка {attempt+1})")
                                await action_logger.log_action(ActionType.COMPONENT_RECOVERY, {"component": "PlatformManager", "attempt": attempt+1}, success=True)
                                break
                            except Exception as retry_error:
                                if attempt == max_retries - 1:
                                    logger.error(f"❌ PlatformManager не удалось восстановить после {max_retries} попыток")
                                    await action_logger.log_action(ActionType.COMPONENT_RECOVERY_FAILED, {"component": "PlatformManager", "attempts": max_retries}, success=False)


                # Проверка других компонентов можно добавить аналогично

            except Exception as e:
                logger.error(f"❌ Ошибка в health_check: {e}", exc_info=True)
                await action_logger.log_action(ActionType.HEALTH_CHECK, {"error": str(e)}, success=False)

    def _should_pause(self) -> bool:
        """Проверка условия для Smart Pause"""
        # Логика Smart Pause (пример)
        # Можно добавить проверку загрузки CPU, доступности API и т.д.
        return False

    async def stop(self):
        """Остановка системы и очистка ресурсов"""
        logger.info("🛑 Остановка Earning Orchestrator...")
        self.running = False
        self.is_running = False

        # Остановить воркеры
        if self.workers:
            logger.info("Stopping workers...")
            for worker in self.workers:
                worker.stop()
            await asyncio.gather(*(w.join() for w in self.workers), return_exceptions=True)
            logger.info("Workers stopped.")

        # Отключить Task Queue
        if self.task_queue:
            await self.task_queue.close()
            logger.info("TaskQueue closed.")

        # Логирование остановки системы
        await action_logger.log_action(
            ActionType.SYSTEM_STOP,
            {"reason": "Normal shutdown"},
            success=True
        )
        logger.info("✅ Earning Orchestrator остановлен.")


    async def run(self):
        """Основной цикл работы с улучшенной обработкой ошибок"""
        logger.info("🚀 Запуск Earning Orchestrator v6.6")

        self.running = True
        self.start_time = datetime.now()
        self.error_count = 0
        self.max_errors = 10
        self.last_error_time = None

        # Запуск SafetyMonitor
        monitor_task = asyncio.create_task(self.safety_monitor.monitor_loop())
        logger.info("✅ SafetyMonitor запущен")

        cycle = 0
        consecutive_errors = 0

        try:
            while self.running:
                cycle += 1

                try:
                    # Основная логика
                    await self._execute_cycle()

                    # Сброс счетчика последовательных ошибок при успехе
                    consecutive_errors = 0

                    # Задержка между циклами
                    await asyncio.sleep(self.cycle_interval)

                except asyncio.CancelledError:
                    logger.info("⏹️ Получен сигнал остановки (CancelledError)")
                    raise  # Пробросить дальше

                except Exception as e:
                    consecutive_errors += 1
                    self.error_count += 1
                    self.last_error_time = datetime.now()

                    logger.error(f"❌ Ошибка в цикле #{cycle}: {e}", exc_info=True)

                    # Уведомление об ошибке
                    try:
                        from telegram.notification import NotificationService
                        notification = NotificationService()

                        severity = "critical" if consecutive_errors > 3 else "high" if consecutive_errors > 1 else "medium"
                        await notification.notify_error(
                            error_type=type(e).__name__,
                            details=str(e)[:200],
                            severity=severity
                        )
                        await action_logger.log_action(ActionType.ERROR_NOTIFICATION, {"severity": severity, "error_type": type(e).__name__}, success=True)

                    except Exception as notify_error:
                        logger.error(f"Ошибка отправки уведомления: {notify_error}")
                        await action_logger.log_action(ActionType.ERROR_NOTIFICATION, {"error": f"Failed to send notification: {notify_error}"}, success=False)


                    # Проверка критического количества ошибок
                    if consecutive_errors >= 5:
                        logger.critical(f"🚨 Критическое количество последовательных ошибок: {consecutive_errors}")
                        logger.info("⏸️ Активация аварийной паузы на 10 минут...")
                        await action_logger.log_action(ActionType.EMERGENCY_PAUSE, {"duration": 600, "consecutive_errors": consecutive_errors}, success=True)

                        await asyncio.sleep(600)
                        consecutive_errors = 0

                    elif self.error_count >= self.max_errors:
                        logger.critical(f"🚨 Достигнут лимит ошибок ({self.max_errors})")
                        logger.info("🛑 Переход в защитный режим...")
                        self.mode = "emergency"
                        self.error_count = 0
                        await action_logger.log_action(ActionType.PROTECTIVE_MODE_ACTIVATED, {"max_errors": self.max_errors}, success=True)

                    else:
                        # Экспоненциальная задержка при ошибках
                        backoff_delay = min(60 * (2 ** consecutive_errors), 600)
                        logger.info(f"⏳ Задержка перед следующей попыткой: {backoff_delay}с")
                        await asyncio.sleep(backoff_delay)

        except asyncio.CancelledError:
            logger.info("⏹️ Основной цикл остановлен (CancelledError)")
        except Exception as e:
            logger.critical(f"💥 Критическая ошибка в основном цикле: {e}", exc_info=True)
            await action_logger.log_action(ActionType.CRITICAL_ERROR, {"error": str(e)}, success=False)


            # Попытка emergency уведомления
            try:
                from telegram.notification import NotificationService
                notification = NotificationService()
                await notification.send_emergency_notification(
                    f"💥 Критическая ошибка в Orchestrator!\n\n"
                    f"Тип: {type(e).__name__}\n"
                    f"Детали: {str(e)[:200]}\n\n"
                    f"Система будет остановлена."
                )
            except Exception as notify_error:
                logger.error(f"Не удалось отправить emergency уведомление: {notify_error}")

        finally:
            await self.stop()
            if monitor_task:
                monitor_task.cancel()
                try:
                    await monitor_task
                except asyncio.CancelledError:
                    pass

    async def _safe_execute(self, coro, error_msg: str = "Ошибка выполнения"):
        """Безопасное выполнение корутины с обработкой ошибок"""
        try:
            return await coro
        except Exception as e:
            logger.error(f"{error_msg}: {e}", exc_info=True)
            await action_logger.log_action(ActionType.SAFE_EXECUTE_ERROR, {"error_msg": error_msg, "details": str(e)}, success=False)

            return None
    
    async def get_real_balance(self) -> Dict[str, any]:
        """Получить реальный баланс из TaskPay"""
        try:
            if hasattr(self, 'taskpay_client') and self.taskpay_client:
                balance = await self.taskpay_client.get_balance()
                return {
                    "total": balance,
                    "per_account": {self.taskpay_client.email: balance},
                    "updated_at": datetime.now().isoformat()
                }
            else:
                logger.warning("TaskPay client not initialized")
                return {
                    "total": 0.0,
                    "per_account": {},
                    "updated_at": datetime.now().isoformat()
                }
        except Exception as e:
            logger.error(f"Failed to get real balance: {e}")
            return {
                "total": 0.0,
                "per_account": {},
                "updated_at": datetime.now().isoformat(),
                "error": str(e)
            }