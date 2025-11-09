import logging
from typing import Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class NotificationService:
    """Сервис для отправки различных типов уведомлений"""
    
    def __init__(self, bot_controller):
        self.bot = bot_controller
        self.notifications_sent = 0
        logger.info("✅ NotificationService инициализирован")
    
    async def notify_withdrawal(self, platform: str, amount_rub: float, amount_usdt: float, tx_id: str):
        """Уведомление об успешном выводе"""
        text = (
            f"✅ <b>Вывод средств</b>\n\n"
            f"📱 Платформа: {platform}\n"
            f"💵 Сумма: {amount_rub:.2f}₽\n"
            f"💎 USDT: {amount_usdt:.4f}\n"
            f"🆔 TX ID: <code>{tx_id}</code>\n"
            f"⏰ Время: {datetime.now().strftime('%H:%M:%S')}"
        )
        
        await self.bot.send_notification(text)
        self.notifications_sent += 1
        logger.info(f"📤 Отправлено уведомление о выводе с {platform}")
    
    async def notify_error(self, error_type: str, details: str):
        """Уведомление об ошибке"""
        text = (
            f"❌ <b>Ошибка</b>\n\n"
            f"📝 Тип: {error_type}\n"
            f"💬 Детали: {details}\n"
            f"⏰ Время: {datetime.now().strftime('%H:%M:%S')}"
        )
        
        await self.bot.send_notification(text)
        self.notifications_sent += 1
        logger.warning(f"⚠️ Отправлено уведомление об ошибке: {error_type}")
    
    async def notify_ban(self, platform: str, account: str):
        """Уведомление о бане аккаунта"""
        text = (
            f"🚫 <b>Аккаунт заблокирован!</b>\n\n"
            f"📱 Платформа: {platform}\n"
            f"👤 Аккаунт: {account}\n"
            f"⚠️ Действие: переключение на резервный\n"
            f"⏰ Время: {datetime.now().strftime('%H:%M:%S')}"
        )
        
        await self.bot.send_notification(text)
        self.notifications_sent += 1
        logger.error(f"🚫 Отправлено уведомление о бане: {platform}/{account}")
    
    async def notify_threshold_reached(self, platform: str, balance: float, threshold: float):
        """Уведомление о достижении порога вывода"""
        text = (
            f"🎯 <b>Достигнут порог вывода</b>\n\n"
            f"📱 Платформа: {platform}\n"
            f"💰 Баланс: {balance:.2f}₽\n"
            f"📊 Порог: {threshold:.2f}₽\n"
            f"⏳ Инициирую автовывод..."
        )
        
        await self.bot.send_notification(text)
        self.notifications_sent += 1
        logger.info(f"🎯 Отправлено уведомление о пороге: {platform}")
    
    async def notify_daily_report(self, report: Dict):
        """Ежедневный отчет"""
        text = (
            f"📊 <b>Ежедневный отчет</b>\n\n"
            f"📅 Дата: {report.get('date', 'н/д')}\n"
            f"💰 Заработано: {report.get('total_earned', 0):.2f}₽\n"
            f"💎 В USDT: {report.get('total_earned_usdt', 0):.4f}\n"
            f"📤 Выводов: {report.get('withdrawals_count', 0)}\n"
            f"✅ Задач: {report.get('tasks_completed', 0)}\n"
            f"⏱ Часов работы: {report.get('work_hours', 0):.1f}\n"
            f"📈 Лучшее задание: {report.get('best_task', 'н/д')}"
        )
        
        await self.bot.send_notification(text)
        self.notifications_sent += 1
        logger.info("📊 Отправлен ежедневный отчет")
    
    async def notify_task_completed(self, task_name: str, reward: float, platform: str):
        """Уведомление о выполненном задании (если включено)"""
        text = (
            f"✅ <b>Задание выполнено</b>\n\n"
            f"📝 Задание: {task_name}\n"
            f"💰 Награда: {reward:.2f}₽\n"
            f"📱 Платформа: {platform}"
        )
        
        if self.bot.config.get('notification_settings', {}).get('on_task_complete', False):
            await self.bot.send_notification(text)
            self.notifications_sent += 1
    
    async def notify_startup(self):
        """Уведомление о запуске агента"""
        text = (
            f"🚀 <b>AI Earning Agent запущен</b>\n\n"
            f"⏰ Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"📊 Режим: автоматический\n"
            f"✅ Мониторинг платформ активирован"
        )
        
        await self.bot.send_notification(text)
        self.notifications_sent += 1
        logger.info("🚀 Отправлено уведомление о запуске")
    
    async def notify_shutdown(self):
        """Уведомление об остановке агента"""
        text = (
            f"🛑 <b>AI Earning Agent остановлен</b>\n\n"
            f"⏰ Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"📊 Отправлено уведомлений: {self.notifications_sent}"
        )
        
        await self.bot.send_notification(text)
        logger.info("🛑 Отправлено уведомление об остановке")
import logging
import os
from typing import Optional, Dict, List
from datetime import datetime, timedelta
from aiogram import Bot
from enum import Enum

logger = logging.getLogger(__name__)


class NotificationPriority(Enum):
    """Приоритеты уведомлений"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class NotificationService:
    """Расширенный сервис отправки уведомлений через Telegram"""
    
    def __init__(self, bot: Optional[Bot] = None):
        self.bot = bot
        self.admin_id = os.getenv('TELEGRAM_ADMIN_ID')
        self.emergency_contacts = self._load_emergency_contacts()
        
        # Настройки уведомлений
        self.notification_settings = {
            'on_withdraw': True,
            'on_task_complete': False,
            'on_error': True,
            'on_ban': True,
            'on_daily_report': True,
            'on_threshold_reached': True,
            'on_performance_drop': True,
            'on_system_events': True
        }
        
        # Счетчики и лимиты
        self.notifications_sent = 0
        self.last_notifications: Dict[str, datetime] = {}
        self.notification_cooldown = timedelta(minutes=5)
        
        if self.admin_id:
            try:
                self.admin_id = int(self.admin_id)
            except ValueError:
                logger.error(f"❌ Неверный формат TELEGRAM_ADMIN_ID: {self.admin_id}")
                self.admin_id = None
        
        logger.info("✅ NotificationService инициализирован с расширенными возможностями")
    
    def _load_emergency_contacts(self) -> List[int]:
        """Загрузка списка emergency контактов"""
        contacts = []
        contacts_env = os.getenv('EMERGENCY_CONTACTS')
        if contacts_env:
            try:
                contacts = [int(c.strip()) for c in contacts_env.split(',') if c.strip().isdigit()]
            except Exception as e:
                logger.warning(f"⚠️ Ошибка парсинга EMERGENCY_CONTACTS: {e}")
        return contacts
    
    def _check_cooldown(self, notification_type: str) -> bool:
        """Проверка cooldown для предотвращения спама"""
        if notification_type in self.last_notifications:
            last_time = self.last_notifications[notification_type]
            if datetime.now() - last_time < self.notification_cooldown:
                return False
        
        self.last_notifications[notification_type] = datetime.now()
        return True
    
    def set_bot(self, bot: Bot):
        """Установить бота для отправки уведомлений"""
        self.bot = bot
    
    async def send_admin_notification(
        self, 
        message: str, 
        parse_mode: str = "HTML",
        priority: NotificationPriority = NotificationPriority.MEDIUM,
        disable_notification: bool = False
    ):
        """Отправить уведомление админу с приоритетом"""
        if not self.bot or not self.admin_id:
            logger.info(f"📢 [Уведомление P{priority.value}]: {message}")
            return
        
        try:
            await self.bot.send_message(
                chat_id=self.admin_id,
                text=message,
                parse_mode=parse_mode,
                disable_notification=disable_notification
            )
            self.notifications_sent += 1
            logger.info(f"✅ Уведомление отправлено админу (приоритет: {priority.name})")
        except Exception as e:
            logger.error(f"❌ Ошибка отправки уведомления: {e}")
    
    async def send_emergency_notification(self, message: str):
        """Отправить критическое уведомление всем emergency контактам"""
        if not self.bot:
            logger.critical(f"🚨 [EMERGENCY]: {message}")
            return
        
        all_contacts = [self.admin_id] + self.emergency_contacts if self.admin_id else self.emergency_contacts
        
        for contact_id in all_contacts:
            try:
                await self.bot.send_message(
                    chat_id=contact_id,
                    text=f"🚨 <b>КРИТИЧЕСКОЕ УВЕДОМЛЕНИЕ</b>\n\n{message}",
                    parse_mode="HTML",
                    disable_notification=False
                )
                logger.critical(f"🚨 Emergency уведомление отправлено: {contact_id}")
            except Exception as e:
                logger.error(f"❌ Ошибка отправки emergency уведомления {contact_id}: {e}")
    
    async def notify_withdrawal(self, platform: str, amount_rub: float, amount_usdt: float, tx_id: str):
        """Уведомление об успешном выводе"""
        if not self.notification_settings['on_withdraw']:
            return
        
        if not self._check_cooldown('withdrawal'):
            return
        
        text = (
            f"💰 <b>Вывод средств успешен</b>\n\n"
            f"📱 Платформа: <code>{platform}</code>\n"
            f"💵 Сумма: <b>{amount_rub:.2f}₽</b>\n"
            f"💎 USDT: <b>{amount_usdt:.4f}</b>\n"
            f"🆔 TX ID: <code>{tx_id}</code>\n"
            f"⏰ {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}"
        )
        
        await self.send_admin_notification(text, priority=NotificationPriority.HIGH)
        logger.info(f"📤 Отправлено уведомление о выводе с {platform}")
    
    async def notify_error(self, error_type: str, details: str, severity: str = "medium"):
        """Уведомление об ошибке с уровнем серьезности"""
        if not self.notification_settings['on_error']:
            return
        
        priority_map = {
            'low': NotificationPriority.LOW,
            'medium': NotificationPriority.MEDIUM,
            'high': NotificationPriority.HIGH,
            'critical': NotificationPriority.CRITICAL
        }
        
        priority = priority_map.get(severity, NotificationPriority.MEDIUM)
        
        emoji_map = {
            'low': '⚠️',
            'medium': '❌',
            'high': '🔴',
            'critical': '🚨'
        }
        
        emoji = emoji_map.get(severity, '❌')
        
        text = (
            f"{emoji} <b>Ошибка в системе</b>\n\n"
            f"📝 Тип: <code>{error_type}</code>\n"
            f"💬 Детали: {details}\n"
            f"📊 Уровень: <b>{severity.upper()}</b>\n"
            f"⏰ {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}"
        )
        
        if severity == 'critical':
            await self.send_emergency_notification(text)
        else:
            await self.send_admin_notification(text, priority=priority)
        
        logger.warning(f"⚠️ Отправлено уведомление об ошибке: {error_type}")
    
    async def notify_ban(self, platform: str, account: str, reason: str = "неизвестно"):
        """Уведомление о бане аккаунта"""
        if not self.notification_settings['on_ban']:
            return
        
        text = (
            f"🚫 <b>Аккаунт заблокирован!</b>\n\n"
            f"📱 Платформа: <code>{platform}</code>\n"
            f"👤 Аккаунт: <code>{account}</code>\n"
            f"📝 Причина: {reason}\n"
            f"⚠️ Действие: переключение на резервный аккаунт\n"
            f"⏰ {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}"
        )
        
        await self.send_admin_notification(text, priority=NotificationPriority.HIGH)
        logger.error(f"🚫 Отправлено уведомление о бане: {platform}/{account}")
    
    async def notify_threshold_reached(self, platform: str, balance: float, threshold: float):
        """Уведомление о достижении порога вывода"""
        if not self.notification_settings['on_threshold_reached']:
            return
        
        text = (
            f"🎯 <b>Достигнут порог вывода</b>\n\n"
            f"📱 Платформа: <code>{platform}</code>\n"
            f"💰 Баланс: <b>{balance:.2f}₽</b>\n"
            f"📊 Порог: <b>{threshold:.2f}₽</b>\n"
            f"⏳ Инициирую автоматический вывод..."
        )
        
        await self.send_admin_notification(text, priority=NotificationPriority.MEDIUM)
        logger.info(f"🎯 Отправлено уведомление о пороге: {platform}")
    
    async def notify_daily_report(self, report: Dict):
        """Ежедневный отчет с детальной статистикой"""
        if not self.notification_settings['on_daily_report']:
            return
        
        text = (
            f"📊 <b>Ежедневный отчет</b>\n"
            f"{'='*30}\n\n"
            f"📅 Дата: {report.get('date', datetime.now().strftime('%d.%m.%Y'))}\n\n"
            f"💰 <b>Заработок:</b>\n"
            f"  • Сегодня: {report.get('total_earned', 0):.2f}₽\n"
            f"  • В USDT: {report.get('total_earned_usdt', 0):.4f}\n"
            f"  • Цель: {report.get('daily_goal', 0):.2f}₽\n\n"
            f"📤 <b>Выводы:</b>\n"
            f"  • Количество: {report.get('withdrawals_count', 0)}\n"
            f"  • Сумма: {report.get('total_withdrawn', 0):.2f}₽\n\n"
            f"✅ <b>Задания:</b>\n"
            f"  • Выполнено: {report.get('tasks_completed', 0)}\n"
            f"  • Успешность: {report.get('success_rate', 0):.1f}%\n\n"
            f"⏱ Часов работы: {report.get('work_hours', 0):.1f}\n"
            f"📈 Лучшее задание: {report.get('best_task', 'н/д')}\n"
            f"🏆 Лучшая платформа: {report.get('best_platform', 'н/д')}"
        )
        
        await self.send_admin_notification(text, priority=NotificationPriority.LOW)
        logger.info("📊 Отправлен ежедневный отчет")
    
    async def notify_task_completed(self, task_name: str, reward: float, platform: str):
        """Уведомление о выполненном задании"""
        if not self.notification_settings['on_task_complete']:
            return
        
        text = (
            f"✅ <b>Задание выполнено</b>\n\n"
            f"📝 Задание: {task_name}\n"
            f"💰 Награда: {reward:.2f}₽\n"
            f"📱 Платформа: {platform}"
        )
        
        await self.send_admin_notification(
            text, 
            priority=NotificationPriority.LOW,
            disable_notification=True
        )
    
    async def notify_performance_drop(self, current_rate: float, expected_rate: float):
        """Уведомление о падении производительности"""
        if not self.notification_settings['on_performance_drop']:
            return
        
        drop_percent = ((expected_rate - current_rate) / expected_rate) * 100
        
        text = (
            f"📉 <b>Падение производительности</b>\n\n"
            f"Текущая скорость: {current_rate:.2f}₽/час\n"
            f"Ожидаемая: {expected_rate:.2f}₽/час\n"
            f"Падение: {drop_percent:.1f}%\n\n"
            f"⚙️ Рекомендуется проверить систему"
        )
        
        await self.send_admin_notification(text, priority=NotificationPriority.MEDIUM)
    
    async def notify_startup(self):
        """Уведомление о запуске системы"""
        if not self.notification_settings['on_system_events']:
            return
        
        text = (
            f"🚀 <b>AI Earning System запущен</b>\n\n"
            f"⏰ {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n"
            f"📊 Режим: автоматический\n"
            f"✅ Все системы работают\n"
            f"💰 Готов к заработку"
        )
        
        await self.send_admin_notification(text, priority=NotificationPriority.MEDIUM)
        logger.info("🚀 Отправлено уведомление о запуске")
    
    async def notify_shutdown(self, stats: Dict):
        """Уведомление об остановке системы"""
        if not self.notification_settings['on_system_events']:
            return
        
        text = (
            f"🛑 <b>AI Earning System остановлен</b>\n\n"
            f"⏰ {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n"
            f"💰 Заработано сегодня: {stats.get('earned_today', 0):.2f}₽\n"
            f"📊 Уведомлений отправлено: {self.notifications_sent}\n"
            f"✅ Задач выполнено: {stats.get('tasks_completed', 0)}"
        )
        
        await self.send_admin_notification(text, priority=NotificationPriority.MEDIUM)
        logger.info("🛑 Отправлено уведомление об остановке")
    
    def get_stats(self) -> Dict:
        """Получить статистику уведомлений"""
        return {
            'total_sent': self.notifications_sent,
            'settings': self.notification_settings,
            'emergency_contacts': len(self.emergency_contacts)
        }
