"""
Centralized callback registry for all Telegram buttons
"""
from enum import Enum

class CallbackRegistry(str, Enum):
    """Registry of all callback data strings"""
    
    # === БАЛАНС ===
    BALANCE_SHOW = "bal_show"
    BALANCE_REFRESH = "bal_refresh"
    BALANCE_WITHDRAW = "bal_withdraw"
    BALANCE_HISTORY = "bal_history"
    BALANCE_AUTO_TOGGLE = "bal_auto_toggle"
    
    # === СТАТИСТИКА ===
    STATS_TODAY = "stats_today"
    STATS_WEEK = "stats_week"
    STATS_MONTH = "stats_month"
    STATS_HEATMAP = "stats_heatmap"
    STATS_CLEAR = "stats_clear"
    STATS_TOP_PLATFORMS = "stats_top_platforms"
    STATS_ML_PREDICTION = "stats_ml_prediction"
    
    # === АГЕНТЫ ===
    AGENT_ARBITRAGE_ON = "agent_arb_on"
    AGENT_ARBITRAGE_OFF = "agent_arb_off"
    AGENT_FACTORY_ON = "agent_factory_on"
    AGENT_FACTORY_OFF = "agent_factory_off"
    AGENT_REPUTATION_ON = "agent_rep_on"
    AGENT_REPUTATION_OFF = "agent_rep_off"
    
    # === ВОРКЕРЫ ===
    WORKERS_START = "workers_start"
    WORKERS_STOP = "workers_stop"
    WORKERS_RESTART = "workers_restart"
    WORKERS_STATUS = "workers_status"
    
    # === НАСТРОЙКИ ===
    SETTINGS_MODE_TOGGLE = "set_mode_toggle"
    SETTINGS_DAILY_TARGET = "set_daily_target"
    SETTINGS_LIMITS = "set_limits"
    SETTINGS_PLATFORM_LIMITS = "set_platform_limits"
    
    # === СИСТЕМА ===
    SYSTEM_REFRESH = "sys_refresh"
    SYSTEM_LOGS = "sys_logs"
    SYSTEM_CLEAR_QUEUE = "sys_clear_queue"
    SYSTEM_EMERGENCY_STOP = "sys_emergency_stop"
    SYSTEM_STATUS = "sys_status"
    
    # === ДЕМО/РЕАЛЬНЫЙ РЕЖИМ ===
    MODE_DEMO = "mode_demo"
    MODE_PRODUCTION = "mode_production"
    
    # === ВЕБ-ПАНЕЛЬ ===
    WEB_PANEL_OPEN = "web_panel_open"
    
    # === НАВИГАЦИЯ ===
    BACK_MAIN = "back_main"
    BACK_SETTINGS = "back_settings"
    BACK_BALANCE = "back_balance"
    BACK_STATS = "back_stats"
    
    # === МЕНЮ ===
    MENU_BALANCE = "menu_balance"
    MENU_STATS = "menu_stats"
    MENU_AGENTS = "menu_agents"
    MENU_SETTINGS = "menu_settings"
    MENU_SYSTEM_STATUS = "menu_system_status"
    MENU_EMERGENCY = "menu_emergency"
    
    # === БАН-ПРОВЕРКА ===
    CHECK_BAN_STATUS = "check_ban_status"
    
    # === ЗАДАЧИ ===
    CHECK_TASKS = "check_tasks"
    
    def __str__(self):
        return self.value

# Валидация при импорте - убедимся что все callbacks уникальны
_values = [item.value for item in CallbackRegistry]
assert len(_values) == len(set(_values)), "Duplicate callback values detected!"

print(f"✅ CallbackRegistry: {len(CallbackRegistry)} unique callbacks registered")
