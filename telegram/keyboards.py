"""
Telegram Keyboards v6.6 - Полная система кнопочного управления с CallbackRegistry
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from typing import List, Dict, Set
from enum import Enum


class CallbackCategory(str, Enum):
    """Категории callback_data для группировки"""
    NAVIGATION = "navigation"
    BALANCE = "balance"
    STATS = "stats"
    AGENTS = "agents"
    SETTINGS = "settings"
    SYSTEM = "system"
    EMERGENCY = "emergency"
    CONSOLE = "console"
    CONFIRMATION = "confirmation"


class CallbackRegistry:
    """
    Единый реестр всех callback_data с валидацией

    Используется для:
    - Проверки валидности callback_data
    - Категоризации кнопок
    - Автоматической генерации списков для тестирования
    - Документирования всех доступных кнопок
    """

    # Все зарегистрированные callback_data по категориям
    CALLBACKS: Dict[CallbackCategory, Set[str]] = {
        CallbackCategory.NAVIGATION: {
            "menu_balance",
            "menu_stats",
            "menu_agents",
            "menu_settings",
            "menu_system_status",
            "menu_emergency",
            "back_main",
            "back_settings",
            "back_balance",
            "back_stats"
        },

        CallbackCategory.BALANCE: {
            "balance_show",
            "balance_auto_on",
            "balance_auto_off",
            "balance_withdraw",
            "balance_history"
        },

        CallbackCategory.STATS: {
            "stats_today",
            "stats_week",
            "stats_month",
            "stats_ml_prediction",
            "stats_top_platforms",
            "stats_heatmap"
        },

        CallbackCategory.AGENTS: {
            "agent_arbitrage_toggle",
            "agent_arbitrage_stats",
            "agent_factory_toggle",
            "agent_factory_products",
            "agent_reputation_toggle",
            "agent_reputation_ratings",
            "agent_reputation_chats",
            "agent_reputation_trends",
            "agents_refresh"
        },

        CallbackCategory.SETTINGS: {
            "settings_daily_target",
            "settings_schedule",
            "settings_platform_limits",
            "settings_notifications",
            "settings_simulation_mode",
            "settings_remote_console"
        },

        CallbackCategory.SYSTEM: {
            "system_refresh",
            "system_get_logs",
            "system_clear_queue"
        },

        CallbackCategory.EMERGENCY: {
            "emergency_status",
            "emergency_stop_all",
            "emergency_withdraw_all",
            "emergency_unlock"
        },

        CallbackCategory.CONSOLE: {
            "console_restart_worker",
            "console_get_logs",
            "console_clear_queue",
            "console_exec_command"
        },

        CallbackCategory.CONFIRMATION: {
            "cancel",
            "cancel_pin"
        }
    }
    
    # Новые callback для earning control (из рекомендаций)
    EARNING_CALLBACKS = {
        "start_earning",
        "pause_earning",
        "show_balance",
        "show_stats",
        "show_settings",
        "emergency_stop"
    }

    @classmethod
    def get_all_callbacks(cls) -> Set[str]:
        """Получить все зарегистрированные callback_data"""
        all_callbacks = set()
        for callbacks in cls.CALLBACKS.values():
            all_callbacks.update(callbacks)
        all_callbacks.update(cls.EARNING_CALLBACKS)
        return all_callbacks

    @classmethod
    def is_valid(cls, callback_data: str) -> bool:
        """Проверить валидность callback_data"""
        # Проверка прямого совпадения
        if callback_data in cls.get_all_callbacks():
            return True

        # Проверка префиксов для динамических callback
        if callback_data.startswith("confirm_"):
            return True

        return False

    @classmethod
    def get_category(cls, callback_data: str) -> CallbackCategory | None:
        """Получить категорию callback_data"""
        for category, callbacks in cls.CALLBACKS.items():
            if callback_data in callbacks:
                return category

        # Динамические callback
        if callback_data.startswith("confirm_"):
            return CallbackCategory.CONFIRMATION

        return None

    @classmethod
    def get_by_category(cls, category: CallbackCategory) -> Set[str]:
        """Получить все callback_data по категории"""
        return cls.CALLBACKS.get(category, set())

    @classmethod
    def get_statistics(cls) -> Dict[str, int]:
        """Получить статистику по категориям"""
        stats = {}
        for category, callbacks in cls.CALLBACKS.items():
            stats[category.value] = len(callbacks)
        stats['total'] = len(cls.get_all_callbacks())
        return stats


class MainKeyboards:
    """Главные клавиатуры системы"""

    @staticmethod
    def main_menu() -> InlineKeyboardMarkup:
        """Главное меню с ВСЕМИ функциями"""
        import os
        
        # Get Replit URL for Web Dashboard
        repl_slug = os.getenv('REPL_SLUG', '')
        repl_owner = os.getenv('REPL_OWNER', '')
        
        # Construct dashboard URL
        if repl_slug and repl_owner:
            dashboard_url = f"https://{repl_slug}.{repl_owner}.repl.co"
        else:
            dashboard_url = "http://0.0.0.0:5000"
        
        buttons = [
            # НОВЫЙ первый ряд - ГЛАВНЫЕ кнопки заработка (из рекомендаций)
            [
                InlineKeyboardButton(text="🚀 Запустить", callback_data="start_earning"),
                InlineKeyboardButton(text="⏸️ Пауза", callback_data="pause_earning")
            ],
            # Второй ряд - основные функции
            [
                InlineKeyboardButton(text="💰 Баланс", callback_data="show_balance"),
                InlineKeyboardButton(text="📊 Статистика", callback_data="show_stats")
            ],
            # Третий ряд - управление
            [
                InlineKeyboardButton(text="🤖 Агенты", callback_data="menu_agents"),
                InlineKeyboardButton(text="⚙️ Настройки", callback_data="show_settings")
            ],
            # Четвертый ряд - система и аккаунты
            [
                InlineKeyboardButton(text="👤 Аккаунты", callback_data="refresh_accounts"),
                InlineKeyboardButton(text="📡 Система", callback_data="menu_system_status")
            ],
            # Пятый ряд - дашборд
            [
                InlineKeyboardButton(text="🌐 Web Dashboard", url=dashboard_url)
            ],
            # Шестой ряд - emergency (КРАСНАЯ кнопка)
            [
                InlineKeyboardButton(text="🆘 Emergency Stop", callback_data="emergency_stop")
            ]
        ]
        
        return InlineKeyboardMarkup(inline_keyboard=buttons)

    @staticmethod
    def balance_menu(auto_withdraw_enabled: bool = True) -> InlineKeyboardMarkup:
        """Меню балансов и выводов - РАСШИРЕННОЕ"""
        auto_status = "✅ Вкл" if auto_withdraw_enabled else "❌ Выкл"
        auto_action = "balance_auto_off" if auto_withdraw_enabled else "balance_auto_on"

        return InlineKeyboardMarkup(inline_keyboard=[
            # Просмотр балансов
            [
                InlineKeyboardButton(text="📈 Показать балансы", callback_data="balance_show")
            ],
            # Управление выводами
            [
                InlineKeyboardButton(text=f"💸 Авто-вывод ({auto_status})", callback_data=auto_action)
            ],
            [
                InlineKeyboardButton(text="➡️ Вывести сейчас", callback_data="balance_withdraw")
            ],
            # История
            [
                InlineKeyboardButton(text="📜 История выводов", callback_data="balance_history")
            ],
            # Возврат
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
        ])

    @staticmethod
    def stats_menu() -> InlineKeyboardMarkup:
        """Меню статистики - ПОЛНОЕ"""
        return InlineKeyboardMarkup(inline_keyboard=[
            # Периоды
            [
                InlineKeyboardButton(text="📅 Сегодня", callback_data="stats_today"),
                InlineKeyboardButton(text="📆 Неделя", callback_data="stats_week")
            ],
            [
                InlineKeyboardButton(text="📈 Месяц", callback_data="stats_month")
            ],
            # Аналитика
            [
                InlineKeyboardButton(text="🔮 ML-прогноз", callback_data="stats_ml_prediction")
            ],
            [
                InlineKeyboardButton(text="🏆 Топ платформ", callback_data="stats_top_platforms")
            ],
            [
                InlineKeyboardButton(text="🗺️ Тепловая карта", callback_data="stats_heatmap")
            ],
            # Возврат
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
        ])

    @staticmethod
    def agents_menu(arbitrage_enabled: bool, factory_enabled: bool, reputation_enabled: bool) -> InlineKeyboardMarkup:
        """Меню управления агентами - РАСШИРЕННОЕ"""
        arb_icon = "🟢" if arbitrage_enabled else "🔴"
        factory_icon = "🟢" if factory_enabled else "🔴"
        rep_icon = "🟢" if reputation_enabled else "🔴"

        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{arb_icon} Арбитраж", callback_data="agent_arbitrage_toggle"),
             InlineKeyboardButton(text="📊 Статистика", callback_data="agent_arbitrage_stats")],
            [InlineKeyboardButton(text=f"{factory_icon} Фабрика продуктов", callback_data="agent_factory_toggle"),
             InlineKeyboardButton(text="📦 Продукты", callback_data="agent_factory_products")],
            [InlineKeyboardButton(text=f"{rep_icon} Репутация", callback_data="agent_reputation_toggle"),
             InlineKeyboardButton(text="⭐ Рейтинги", callback_data="agent_reputation_ratings")],
            [InlineKeyboardButton(text="💬 Чаты с заказчиками", callback_data="agent_reputation_chats")],
            [InlineKeyboardButton(text="📈 Тренды репутации", callback_data="agent_reputation_trends")],
            [InlineKeyboardButton(text="🔄 Обновить всё", callback_data="agents_refresh")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
        ])
    
    @staticmethod
    def reputation_chat_menu(chat_id: str) -> InlineKeyboardMarkup:
        """Меню для работы с конкретным чатом"""
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📩 Показать AI-ответы", callback_data=f"chat_ai_responses_{chat_id}")],
            [InlineKeyboardButton(text="✍️ Написать свой ответ", callback_data=f"chat_custom_response_{chat_id}")],
            [InlineKeyboardButton(text="✅ Отметить прочитанным", callback_data=f"chat_mark_read_{chat_id}")],
            [InlineKeyboardButton(text="🔙 К списку чатов", callback_data="agent_reputation_chats")]
        ])

    @staticmethod
    def settings_menu() -> InlineKeyboardMarkup:
        """Меню настроек - ПОЛНОЕ"""
        return InlineKeyboardMarkup(inline_keyboard=[
            # Основные настройки
            [
                InlineKeyboardButton(text="🎯 Цель дня", callback_data="settings_daily_target"),
                InlineKeyboardButton(text="⏰ График", callback_data="settings_schedule")
            ],
            # Лимиты и уведомления
            [
                InlineKeyboardButton(text="📈 Лимиты", callback_data="settings_platform_limits"),
                InlineKeyboardButton(text="🔔 Уведомления", callback_data="settings_notifications")
            ],
            # Режимы работы
            [
                InlineKeyboardButton(text="🔄 Режим работы", callback_data="settings_simulation_mode")
            ],
            # Дополнительные функции
            [
                InlineKeyboardButton(text="📡 Удаленная консоль", callback_data="settings_remote_console")
            ],
            # Возврат
            [InlineKeyboardButton(text="🔙 Назад в главное меню", callback_data="back_main")]
        ])

    @staticmethod
    def back_button(callback_data: str) -> InlineKeyboardMarkup:
        """Универсальная кнопка назад"""
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data=callback_data)]
        ])

    @staticmethod
    def system_status_menu() -> InlineKeyboardMarkup:
        """Меню статуса системы - РАСШИРЕННОЕ"""
        return InlineKeyboardMarkup(inline_keyboard=[
            # Обновление и мониторинг
            [
                InlineKeyboardButton(text="🔄 Обновить статус", callback_data="system_refresh")
            ],
            # Управление
            [
                InlineKeyboardButton(text="📥 Получить логи", callback_data="system_get_logs")
            ],
            [
                InlineKeyboardButton(text="🗑️ Очистить очередь", callback_data="system_clear_queue")
            ],
            # Возврат
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
        ])

    @staticmethod
    def emergency_menu() -> InlineKeyboardMarkup:
        """Экстренное меню"""
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🚨 Emergency Status", callback_data="emergency_status")],
            [InlineKeyboardButton(text="🛑 Остановить всё", callback_data="emergency_stop_all")],
            [InlineKeyboardButton(text="💸 Вывести всё", callback_data="emergency_withdraw_all")],
            [InlineKeyboardButton(text="🔓 Разблокировать", callback_data="emergency_unlock")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
        ])

    @staticmethod
    def confirmation_menu(action: str) -> InlineKeyboardMarkup:
        """Меню подтверждения действия"""
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"confirm_{action}")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")]
        ])

    @staticmethod
    def pin_input_menu() -> InlineKeyboardMarkup:
        """Меню для ввода PIN"""
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_pin")]
        ])

    @staticmethod
    def remote_console_menu() -> InlineKeyboardMarkup:
        """Меню удаленной консоли"""
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Перезапустить воркер", callback_data="console_restart_worker")],
            [InlineKeyboardButton(text="📥 Получить логи", callback_data="console_get_logs")],
            [InlineKeyboardButton(text="🗑️ Очистить очередь", callback_data="console_clear_queue")],
            [InlineKeyboardButton(text="⚡ Выполнить команду", callback_data="console_exec_command")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_settings")]
        ])


class TelegramKeyboards:
    """Обратная совместимость со старым названием"""

    def __init__(self):
        self.main = MainKeyboards()