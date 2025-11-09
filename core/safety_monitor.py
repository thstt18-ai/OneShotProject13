"""
Safety Monitor - Мониторинг безопасности и Emergency Mode
Автоматическое обнаружение подозрительной активности и аварийные меры
"""

import asyncio
import logging
import json
import yaml
import zipfile
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path
from collections import deque
import os

logger = logging.getLogger(__name__)


class SafetyMonitor:
    """Монитор безопасности с Emergency Mode"""

    def __init__(self, orchestrator=None, telegram_bot=None):
        self.orchestrator = orchestrator
        self.telegram_bot = telegram_bot

        # Загрузка конфигурации
        self._load_config()

        # Метрики безопасности
        self.metrics = {
            'bans_count': 0,
            'ip_changes': 0,
            'auth_errors': 0,
            'task_speed_anomalies': 0,
            'new_devices': 0,
            'tasks_completed': 0,  # Добавлено для мониторинга
            'errors': 0,           # Добавлено для мониторинга
        }

        # История событий (последний час)
        self.event_history = {
            'bans': deque(maxlen=100),
            'ip_changes': deque(maxlen=50),
            'auth_errors': deque(maxlen=50),
            'device_changes': deque(maxlen=20)
        }

        # Отслеживание известных значений
        self.known_ips = set()
        self.known_devices = set()
        self.current_ip = None
        self.last_task_speed = 0
        self._last_tasks_completed = 0  # Для детекции аномалий
        self._action_history = deque(maxlen=100) # Для детекции паттернов
        self._task_timestamps = deque(maxlen=20) # Для детекции паттернов


        # Статус Emergency Mode
        self.emergency_mode_active = False
        self.emergency_triggered_at = None
        self.emergency_reason = None

        # Бэкапы
        self.backup_dir = Path('backups')
        self.backup_dir.mkdir(exist_ok=True)

        # Параметры мониторинга
        self.check_interval = 60  # Интервал проверки в секундах

        logger.info("✅ SafetyMonitor инициализирован")

    def _load_config(self):
        """Загрузка конфигурации из admin.yaml"""
        try:
            import re
            def replace_var(match):
                var_name = match.group(1)
                return os.getenv(var_name, match.group(0))

            with open('config/admin.yaml', 'r', encoding='utf-8') as f:
                config_text = f.read()

            config_text = re.sub(r'\$\{([^}]+)\}', replace_var, config_text)
            admin_config = yaml.safe_load(config_text)

            emergency_config = admin_config.get('emergency', {})

            # Загрузка emergency контактов из env или конфига
            contacts_env = os.getenv('EMERGENCY_CONTACTS')
            if contacts_env:
                try:
                    self.emergency_contacts = [int(c.strip()) for c in contacts_env.split(',') if c.strip().isdigit()]
                except Exception as e:
                    logger.warning(f"⚠️ Ошибка парсинга EMERGENCY_CONTACTS: {e}")
                    self.emergency_contacts = emergency_config.get('emergency_contacts', [])
            else:
                self.emergency_contacts = emergency_config.get('emergency_contacts', [])

            self.auto_withdraw_threshold = emergency_config.get('auto_withdraw_threshold_rub', 100)
            self.emergency_ip_whitelist = set(emergency_config.get('emergency_ip_whitelist', []))

            # Пороги срабатывания
            self.ban_threshold = emergency_config.get('ban_threshold_per_hour', 2)
            self.ip_change_threshold = emergency_config.get('ip_change_threshold', 3)
            self.auth_error_threshold = emergency_config.get('auth_error_threshold', 5)

            # Параметры для расширенного мониторинга
            self.check_interval = emergency_config.get('check_interval_seconds', 60)

            logger.info("✅ Конфигурация безопасности загружена")

        except FileNotFoundError:
            logger.warning("⚠️ config/admin.yaml не найден, используются defaults")
            self.emergency_contacts = []
            self.auto_withdraw_threshold = 100
            self.emergency_ip_whitelist = set()
            self.ban_threshold = 2
            self.ip_change_threshold = 3
            self.auth_error_threshold = 5
            self.check_interval = 60


    def log_action(self, action: str):
        """Логирует действие для анализа паттернов"""
        self._action_history.append(action)

    def log_task_completion(self):
        """Логирует успешное выполнение задачи"""
        self.metrics['tasks_completed'] += 1
        self._task_timestamps.append(datetime.now())
        self.log_action("task_completed")


    def log_error(self, error_details: str):
        """Логирует ошибку"""
        self.metrics['errors'] += 1
        logger.error(f"❌ Ошибка выполнения: {error_details}")
        self.log_action("error_occurred")

    def log_ban(self, platform: str, reason: str):
        """Зарегистрировать бан"""
        event = {
            'timestamp': datetime.now(),
            'platform': platform,
            'reason': reason
        }

        self.event_history['bans'].append(event)
        self.metrics['bans_count'] += 1
        self.log_action("ban_registered")

        logger.warning(f"🚫 Зарегистрирован бан: {platform} - {reason}")

        # Проверка порога
        self._check_emergency_triggers()

    def log_ip_change(self, old_ip: str, new_ip: str):
        """Зарегистрировать смену IP"""
        # Проверка whitelist
        if new_ip in self.emergency_ip_whitelist:
            logger.info(f"✅ IP {new_ip} в whitelist")
            return

        event = {
            'timestamp': datetime.now(),
            'old_ip': old_ip,
            'new_ip': new_ip
        }

        self.event_history['ip_changes'].append(event)
        self.metrics['ip_changes'] += 1
        self.current_ip = new_ip
        self.known_ips.add(new_ip)
        self.log_action("ip_changed")

        logger.warning(f"🔄 Смена IP: {old_ip} → {new_ip}")

        self._check_emergency_triggers()

    def log_auth_error(self, platform: str, error: str):
        """Зарегистрировать ошибку авторизации"""
        event = {
            'timestamp': datetime.now(),
            'platform': platform,
            'error': error
        }

        self.event_history['auth_errors'].append(event)
        self.metrics['auth_errors'] += 1
        self.log_action("auth_error")

        logger.warning(f"🔐 Ошибка авторизации: {platform} - {error}")

        self._check_emergency_triggers()

    def log_new_device(self, device_fingerprint: str):
        """Зарегистрировать новое устройство"""
        if device_fingerprint not in self.known_devices:
            event = {
                'timestamp': datetime.now(),
                'fingerprint': device_fingerprint
            }

            self.event_history['device_changes'].append(event)
            self.metrics['new_devices'] += 1
            self.known_devices.add(device_fingerprint)
            self.log_action("new_device_detected")

            logger.warning(f"📱 Обнаружено новое устройство: {device_fingerprint[:16]}...")

            self._check_emergency_triggers()

    def log_task_speed_anomaly(self, platform: str, speed_ratio: float):
        """Зарегистрировать аномалию скорости выполнения"""
        if speed_ratio > 2.0 or speed_ratio < 0.3:
            self.metrics['task_speed_anomalies'] += 1
            self.log_action("task_speed_anomaly")
            logger.warning(f"⚡ Аномальная скорость на {platform}: {speed_ratio:.1f}x от нормальной")

    def _check_emergency_triggers(self):
        """Проверка триггеров Emergency Mode"""
        if self.emergency_mode_active:
            return

        now = datetime.now()
        hour_ago = now - timedelta(hours=1)

        # Подсчет событий за последний час
        recent_bans = sum(1 for event in self.event_history['bans'] if event['timestamp'] > hour_ago)
        recent_ip_changes = sum(1 for event in self.event_history['ip_changes'] if event['timestamp'] > hour_ago)
        recent_auth_errors = sum(1 for event in self.event_history['auth_errors'] if event['timestamp'] > hour_ago)

        # Проверка триггеров
        triggers = []

        if recent_bans >= self.ban_threshold:
            triggers.append(f"Банов за час: {recent_bans} (порог: {self.ban_threshold})")

        if recent_ip_changes >= self.ip_change_threshold:
            triggers.append(f"Смен IP за час: {recent_ip_changes} (порог: {self.ip_change_threshold})")

        if recent_auth_errors >= self.auth_error_threshold:
            triggers.append(f"Ошибок авторизации: {recent_auth_errors} (порог: {self.auth_error_threshold})")

        if triggers:
            reason = "; ".join(triggers)
            logger.critical(f"🚨 АКТИВАЦИЯ EMERGENCY MODE: {reason}")
            # Создать задачу только если есть event loop
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.create_task(self.activate_emergency_mode(reason))
                else:
                    logger.warning("⚠️ Event loop не запущен, запускаем синхронно")
                    asyncio.run(self.activate_emergency_mode(reason))
            except RuntimeError:
                logger.warning("⚠️ Event loop недоступен, создаем новый")
                asyncio.run(self.activate_emergency_mode(reason))

    async def activate_emergency_mode(self, reason: str):
        """Активация аварийного режима"""
        if self.emergency_mode_active:
            logger.warning("⚠️ Emergency Mode уже активен")
            return

        self.emergency_mode_active = True
        self.emergency_triggered_at = datetime.now()
        self.emergency_reason = reason

        logger.critical("="*60)
        logger.critical("🚨 EMERGENCY MODE АКТИВИРОВАН")
        logger.critical(f"Причина: {reason}")
        logger.critical("="*60)

        # 1. Остановить всех агентов кроме Payment Handler
        await self._stop_all_agents()

        # 2. Создать бэкап конфигурации
        backup_path = await self._create_emergency_backup()

        # 3. Автовывод всех средств
        withdrawal_results = await self._emergency_withdraw_all()

        # 4. Уведомление в Telegram
        await self._send_emergency_notification(reason, backup_path, withdrawal_results)

        logger.critical("✅ Emergency Mode полностью активирован")

    async def _stop_all_agents(self):
        """Остановить всех агентов кроме Payment Handler"""
        logger.warning("🛑 Остановка всех агентов...")

        if not self.orchestrator:
            logger.warning("⚠️ Orchestrator не подключен")
            return

        try:
            # Остановить основной цикл
            if hasattr(self.orchestrator, 'stop_system'):
                self.orchestrator.stop_system()

            # Остановить агентов
            if hasattr(self.orchestrator, 'arbitrage_agent') and self.orchestrator.arbitrage_agent:
                self.orchestrator.arbitrage_agent.disable()
                logger.info("✅ ArbitrageAgent остановлен")

            if hasattr(self.orchestrator, 'product_factory_agent') and self.orchestrator.product_factory_agent:
                self.orchestrator.product_factory_agent.disable()
                logger.info("✅ ProductFactoryAgent остановлен")

            if hasattr(self.orchestrator, 'reputation_agent') and self.orchestrator.reputation_agent:
                self.orchestrator.reputation_agent.disable()
                logger.info("✅ ReputationAgent остановлен")

            # Остановить воркеры
            if hasattr(self.orchestrator, 'workers'):
                for worker in self.orchestrator.workers:
                    worker.stop()
                logger.info("✅ Воркеры остановлены")

            logger.warning("✅ Все агенты остановлены (кроме Payment Handler)")

        except Exception as e:
            logger.error(f"❌ Ошибка остановки агентов: {e}")

    async def _create_emergency_backup(self) -> str:
        """Создать аварийный бэкап конфигурации"""
        logger.info("💾 Создание аварийного бэкапа...")

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"emergency_{timestamp}.zip"
        backup_path = self.backup_dir / backup_filename

        try:
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # Конфигурационные файлы
                config_files = [
                    'config/settings.json',
                    'config/admin.yaml',
                    'config/crypto.yaml',
                    'config/telegram.yaml',
                    'config/platforms.yaml',
                    'config/browser_profiles.yaml'
                ]

                for config_file in config_files:
                    if Path(config_file).exists():
                        zipf.write(config_file)

                # История заработков
                if Path('data/earnings_history.json').exists():
                    zipf.write('data/earnings_history.json')

                # База данных аккаунтов
                if Path('data/accounts.db').exists():
                    zipf.write('data/accounts.db')

                # Метаданные Emergency
                emergency_meta = {
                    'triggered_at': self.emergency_triggered_at.isoformat(),
                    'reason': self.emergency_reason,
                    'metrics': self.metrics,
                    'known_ips': list(self.known_ips),
                    'known_devices': list(self.known_devices)
                }

                meta_path = self.backup_dir / f'emergency_meta_{timestamp}.json'
                with open(meta_path, 'w', encoding='utf-8') as f:
                    json.dump(emergency_meta, f, indent=2, ensure_ascii=False)

                zipf.write(meta_path, arcname='emergency_meta.json')
                meta_path.unlink()  # Удалить временный файл

            logger.info(f"✅ Бэкап создан: {backup_path}")
            return str(backup_path)

        except Exception as e:
            logger.error(f"❌ Ошибка создания бэкапа: {e}")
            return ""

    async def _emergency_withdraw_all(self) -> Dict:
        """Аварийный вывод всех средств"""
        logger.warning("💸 АВАРИЙНЫЙ ВЫВОД ВСЕХ СРЕДСТВ...")

        if not self.orchestrator or not hasattr(self.orchestrator, 'payment_handler'):
            logger.error("❌ Payment Handler недоступен")
            return {'error': 'Payment Handler недоступен'}

        try:
            # Получить балансы
            balances = self.orchestrator.platform_manager.get_all_balances()

            results = {}
            total_withdrawn = 0.0

            for platform, balance in balances.items():
                if balance >= self.auto_withdraw_threshold:
                    logger.info(f"💸 Вывод с {platform}: {balance}₽")

                    result = self.orchestrator.payment_handler.check_and_withdraw(platform, balance)

                    if result.get('status') == 'success':
                        total_withdrawn += balance
                        results[platform] = {
                            'success': True,
                            'amount': balance,
                            'tx_id': result.get('tx_id')
                        }
                    else:
                        results[platform] = {
                            'success': False,
                            'error': result.get('error', 'Unknown error')
                        }
                else:
                    results[platform] = {
                        'success': False,
                        'error': f'Баланс {balance}₽ ниже порога {self.auto_withdraw_threshold}₽'
                    }

            logger.warning(f"✅ Аварийный вывод завершен: {total_withdrawn}₽")

            return {
                'total_withdrawn': total_withdrawn,
                'platforms': results
            }

        except Exception as e:
            logger.error(f"❌ Ошибка аварийного вывода: {e}")
            return {'error': str(e)}

    async def _send_emergency_notification(self, reason: str, backup_path: str, withdrawal_results: Dict):
        """Отправить уведомление в Telegram"""
        if not self.telegram_bot:
            logger.warning("⚠️ Telegram Bot не подключен")
            return

        try:
            # Формирование сообщения
            message = f"""
🚨 <b>EMERGENCY MODE АКТИВИРОВАН</b> 🚨

⚠️ <b>Причина:</b>
{reason}

⏰ <b>Время:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

💾 <b>Бэкап:</b>
{Path(backup_path).name if backup_path else 'Не создан'}

💸 <b>Аварийный вывод:</b>
Выведено: {withdrawal_results.get('total_withdrawn', 0):.2f}₽
"""

            # Детали по платформам
            platforms_info = withdrawal_results.get('platforms', {})
            if platforms_info:
                message += "\n<b>Статус по платформам:</b>\n"
                for platform, result in platforms_info.items():
                    icon = "✅" if result.get('success') else "❌"
                    amount = result.get('amount', 0)
                    message += f"{icon} {platform}: {amount:.2f}₽\n"

            message += "\n<b>Действия:</b>"

            # Создание клавиатуры с кнопками
            keyboard = None
            try:
                from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

                buttons = [
                    [
                        InlineKeyboardButton(text="🔓 Разблокировать", callback_data="emergency_unlock"),
                        InlineKeyboardButton(text="📞 Поддержка", callback_data="emergency_support")
                    ],
                    [
                        InlineKeyboardButton(text="📊 Статус", callback_data="emergency_status"),
                        InlineKeyboardButton(text="💾 Скачать бэкап", callback_data="emergency_backup")
                    ]
                ]
                keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
            except ImportError:
                logger.warning("⚠️ aiogram не установлен, кнопки недоступны")

            # Отправка всем emergency контактам
            for chat_id in self.emergency_contacts:
                try:
                    if keyboard:
                        await self.telegram_bot.send_message(
                            chat_id,
                            message,
                            parse_mode="HTML",
                            reply_markup=keyboard
                        )
                    else:
                        await self.telegram_bot.send_message(
                            chat_id,
                            message,
                            parse_mode="HTML"
                        )
                    logger.info(f"✅ Уведомление отправлено: {chat_id}")
                except Exception as e:
                    logger.error(f"❌ Ошибка отправки уведомления в {chat_id}: {e}")

        except Exception as e:
            logger.error(f"❌ Ошибка отправки Emergency уведомления: {e}")

    async def deactivate_emergency_mode(self, admin_id: int) -> bool:
        """Деактивация Emergency Mode (требует подтверждения админа)"""
        if not self.emergency_mode_active:
            logger.warning("⚠️ Emergency Mode не активен")
            return False

        logger.info(f"🔓 Деактивация Emergency Mode (админ: {admin_id})")

        self.emergency_mode_active = False

        # Запуск системы
        if self.orchestrator:
            if hasattr(self.orchestrator, 'start_system'):
                self.orchestrator.start_system()

            # Включить агентов
            if hasattr(self.orchestrator, 'arbitrage_agent') and self.orchestrator.arbitrage_agent:
                self.orchestrator.arbitrage_agent.enable()

            if hasattr(self.orchestrator, 'product_factory_agent') and self.orchestrator.product_factory_agent:
                self.orchestrator.product_factory_agent.enable()

            if hasattr(self.orchestrator, 'reputation_agent') and self.orchestrator.reputation_agent:
                self.orchestrator.reputation_agent.enable()

        logger.info("✅ Emergency Mode деактивирован, система перезапущена")
        return True

    async def restore_from_backup(self, backup_path: str) -> bool:
        """Восстановление из бэкапа"""
        logger.info(f"♻️ Восстановление из бэкапа: {backup_path}")

        try:
            with zipfile.ZipFile(backup_path, 'r') as zipf:
                # Извлечь все файлы
                zipf.extractall()

            logger.info("✅ Бэкап восстановлен")
            return True

        except Exception as e:
            logger.error(f"❌ Ошибка восстановления из бэкапа: {e}")
            return False

    def get_status(self) -> Dict:
        """Получить статус безопасности"""
        now = datetime.now()
        hour_ago = now - timedelta(hours=1)

        # События за последний час
        recent_bans = sum(1 for event in self.event_history['bans'] if event['timestamp'] > hour_ago)
        recent_ip_changes = sum(1 for event in self.event_history['ip_changes'] if event['timestamp'] > hour_ago)
        recent_auth_errors = sum(1 for event in self.event_history['auth_errors'] if event['timestamp'] > hour_ago)

        return {
            'emergency_mode_active': self.emergency_mode_active,
            'emergency_triggered_at': self.emergency_triggered_at.isoformat() if self.emergency_triggered_at else None,
            'emergency_reason': self.emergency_reason,
            'metrics': self.metrics,
            'recent_events': {
                'bans_last_hour': recent_bans,
                'ip_changes_last_hour': recent_ip_changes,
                'auth_errors_last_hour': recent_auth_errors
            },
            'thresholds': {
                'ban_threshold': self.ban_threshold,
                'ip_change_threshold': self.ip_change_threshold,
                'auth_error_threshold': self.auth_error_threshold
            },
            'known_ips_count': len(self.known_ips),
            'known_devices_count': len(self.known_devices)
        }

    async def monitor_loop(self):
        """Основной цикл мониторинга с расширенными проверками"""
        logger.info("👁️ Запуск SafetyMonitor loop...")

        anomaly_count = 0
        last_anomaly_time = None

        while True:
            try:
                await asyncio.sleep(self.check_interval)

                # Проверка всех метрик
                await self._check_all_metrics()

                # Детекция аномалий в паттернах активности
                is_anomaly = await self._detect_anomalies()
                if is_anomaly:
                    anomaly_count += 1
                    last_anomaly_time = datetime.now()
                    logger.warning(f"⚠️ Обнаружена аномалия в поведении системы (#{anomaly_count})")

                    # Если слишком много аномалий за короткий период
                    if anomaly_count > 3:
                        logger.critical("🚨 Критическое количество аномалий! Активирую защитный режим")
                        await self._activate_protection_mode()
                        anomaly_count = 0

                # Сброс счетчика если прошло достаточно времени
                if last_anomaly_time and (datetime.now() - last_anomaly_time).seconds > 1800:
                    anomaly_count = 0

                # Проверка подозрительных паттернов
                await self._check_suspicious_patterns()

            except asyncio.CancelledError:
                logger.info("⏹️ SafetyMonitor остановлен")
                break
            except Exception as e:
                logger.error(f"❌ Ошибка в SafetyMonitor loop: {e}", exc_info=True)

    async def _check_all_metrics(self):
        """Общая проверка метрик и событий"""
        # Здесь могут быть дополнительные проверки, если они не встроены в log_ методы
        pass

    async def _detect_anomalies(self) -> bool:
        """Детекция аномалий в поведении системы"""
        try:
            # Проверка аномально высокой скорости выполнения задач
            if hasattr(self, '_last_tasks_completed'):
                tasks_per_minute = (self.metrics['tasks_completed'] - self._last_tasks_completed) / (self.check_interval / 60)
                if tasks_per_minute > 30:  # Более 30 задач в минуту подозрительно
                    logger.warning(f"⚠️ Аномально высокая скорость: {tasks_per_minute:.1f} задач/мин")
                    return True

            self._last_tasks_completed = self.metrics['tasks_completed']

            # Проверка аномального процента ошибок
            if self.metrics['tasks_completed'] > 0:
                error_rate = self.metrics['errors'] / self.metrics['tasks_completed']
                if error_rate > 0.3:  # Более 30% ошибок
                    logger.warning(f"⚠️ Высокий процент ошибок: {error_rate*100:.1f}%")
                    return True

            return False

        except Exception as e:
            logger.error(f"❌ Ошибка детекции аномалий: {e}")
            return False

    async def _check_suspicious_patterns(self):
        """Проверка подозрительных паттернов активности"""
        try:
            # Анализ последних действий
            if len(self._action_history) < 10:
                return

            # Проверка на повторяющиеся ошибки
            recent_actions = list(self._action_history)[-20:]
            error_count = recent_actions.count("error_occurred")

            if error_count > 10:
                logger.warning(f"⚠️ Много ошибок за последнее время: {error_count}/20")

        except Exception as e:
            logger.error(f"❌ Ошибка проверки паттернов: {e}")

    async def _activate_protection_mode(self):
        """Активация защитного режима при аномалиях"""
        logger.warning("🛡️ Активация защитного режима")

        # Замедлить выполнение задач
        if self.orchestrator:
            original_interval = self.orchestrator.cycle_interval
            self.orchestrator.cycle_interval = original_interval * 2
            logger.info(f"⏱️ Интервал циклов увеличен: {original_interval}s → {self.orchestrator.cycle_interval}s")

            # Вернуть обратно через 30 минут
            await asyncio.sleep(1800)
            self.orchestrator.cycle_interval = original_interval
            logger.info("✅ Защитный режим деактивирован")

    async def check_account_health(self) -> Dict[str, Any]:
        """Проверка здоровья аккаунтов"""
        health_status = {
            'all_healthy': True,
            'banned_accounts': [],
            'low_balance_accounts': [],
            'recommendations': []
        }

        # Проверка TaskPay аккаунта
        if hasattr(self.orchestrator, 'taskpay_client'):
            try:
                if self.orchestrator.taskpay_client.is_authenticated:
                    is_banned = await self.orchestrator.taskpay_client.check_ban_status()

                    if is_banned:
                        health_status['all_healthy'] = False
                        health_status['banned_accounts'].append('taskpay')
                        health_status['recommendations'].append('🚨 TaskPay аккаунт забанен! Немедленно остановите работу.')

                        # Критический алерт
                        if self.telegram_bot:
                            await self.telegram_bot.send_message(
                                chat_id=os.getenv('TELEGRAM_ADMIN_ID'),
                                text=f"🚨 КРИТИЧНО: TaskPay аккаунт {self.orchestrator.taskpay_client.email} забанен!"
                            )
            except Exception as e:
                logger.error(f"Ошибка проверки TaskPay: {e}")

        return health_status


# Глобальный экземпляр
safety_monitor = SafetyMonitor()