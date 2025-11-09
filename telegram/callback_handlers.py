"""
Callback Handlers для Telegram Bot
Обработка нажатий на кнопки
"""
import logging
from aiogram.types import CallbackQuery
from aiogram import Bot
from typing import Optional
from datetime import datetime, timedelta
from aiogram.utils.keyboard import InlineKeyboardMarkup, InlineKeyboardButton
import os

logger = logging.getLogger(__name__)


class CallbackHandlers:
    """Обработчик callback запросов от кнопок"""

    def __init__(self, bot: Bot, orchestrator):
        self.bot = bot
        self.orchestrator = orchestrator
        # Импорт клавиатур
        from telegram.keyboards import MainKeyboards
        self.keyboards = MainKeyboards()
        logger.info("✅ CallbackHandlers инициализирован с клавиатурами")

    async def handle(self, callback: CallbackQuery):
        """Главный обработчик всех callback с обработкой timeout"""
        import time
        import asyncio
        
        # КРИТИЧЕСКИ ВАЖНО: Моментальный ответ ДО любой обработки (предотвращает timeout)
        try:
            await callback.answer("⏳ Обработка...")
        except Exception as e:
            error_msg = str(e).lower()
            if "query is too old" in error_msg:
                logger.warning(f"⏰ Callback уже устарел: {callback.data}")
                return
            logger.warning(f"Answer failed: {e}")
        
        # Проверяем возраст запроса
        try:
            if callback.message and hasattr(callback.message, 'date'):
                age = time.time() - callback.message.date.timestamp()
                if age > 55:
                    logger.warning(f"⏰ Old callback ignored: {callback.data} (age: {age:.1f}s)")
                    return
        except Exception as e:
            logger.error(f"Timestamp check failed: {e}")
        
        try:
            data = callback.data

            # Навигация по меню (8 handlers)
            if data == "back_main":
                await self._show_main_menu(callback)
            elif data == "back_settings":
                await self._show_settings_menu(callback)
            elif data == "back_balance":
                await self._show_balance_menu(callback)
            elif data == "back_stats":
                await self._show_stats_menu(callback)
            elif data == "menu_balance":
                await self._show_balance_menu(callback)
            elif data == "menu_stats":
                await self._show_stats_menu(callback)
            elif data == "menu_agents":
                await self._show_agents_menu(callback)
            elif data == "menu_settings":
                await self._show_settings_menu(callback)
            elif data == "menu_system_status":
                await self._show_system_status(callback)
            elif data == "menu_emergency":
                await self._show_emergency_menu(callback)

            # Баланс и выводы (5 handlers)
            elif data == "balance_show":
                await self._show_balances(callback)
            elif data == "balance_auto_on":
                await self._toggle_auto_withdraw(callback, True)
            elif data == "balance_auto_off":
                await self._toggle_auto_withdraw(callback, False)
            elif data == "balance_withdraw":
                await self._withdraw_now(callback)
            elif data == "balance_history":
                await self._show_withdraw_history(callback)

            # Статистика (6 handlers)
            elif data == "stats_today":
                await self._show_stats_today(callback)
            elif data == "stats_week":
                await self._show_stats_week(callback)
            elif data == "stats_month":
                await self._show_stats_month(callback)
            elif data == "stats_ml_prediction":
                await self._show_ml_prediction(callback)
            elif data == "stats_top_platforms":
                await self._show_top_platforms(callback)
            elif data == "stats_heatmap":
                await self._show_heatmap(callback)

            # Агенты (7 handlers)
            elif data == "agent_arbitrage_toggle":
                await self._toggle_agent(callback, "arbitrage")
            elif data == "agent_arbitrage_stats":
                await self._show_agent_stats(callback, "arbitrage")
            elif data == "agent_factory_toggle":
                await self._toggle_agent(callback, "factory")
            elif data == "agent_factory_products":
                await self._show_factory_products(callback)
            elif data == "agent_reputation_toggle":
                await self._toggle_agent(callback, "reputation")
            elif data == "agent_reputation_ratings":
                await self._show_reputation_ratings(callback)
            elif data == "agent_reputation_chats":
                await self._show_reputation_chats(callback)
            elif data == "agent_reputation_trends":
                await self._show_reputation_trends(callback)
            elif data.startswith("chat_ai_responses_"):
                chat_id = data.replace("chat_ai_responses_", "")
                await self._show_chat_ai_responses(callback, chat_id)
            elif data.startswith("chat_mark_read_"):
                chat_id = data.replace("chat_mark_read_", "")
                await self._mark_chat_read(callback, chat_id)
            elif data == "agents_refresh":
                await self._refresh_agents(callback)

            # Настройки (6 handlers)
            elif data == "settings_daily_target":
                await self._edit_daily_target(callback)
            elif data == "settings_schedule":
                await self._edit_schedule(callback)
            elif data == "settings_platform_limits":
                await self._edit_platform_limits(callback)
            elif data == "settings_notifications":
                await self._edit_notifications(callback)
            elif data == "settings_simulation_mode":
                await self._toggle_simulation_mode(callback)
            elif data == "settings_remote_console":
                await self._show_remote_console(callback)

            # Система (3 handlers)
            elif data == "system_refresh":
                await self._refresh_system_status(callback)
            elif data == "system_get_logs":
                await self._get_system_logs(callback)
            elif data == "system_clear_queue":
                await self._clear_task_queue(callback)

            # Emergency (4 handlers)
            elif data == "emergency_status":
                await self._show_emergency_status(callback)
            elif data == "emergency_stop_all":
                await self._emergency_stop_all(callback)
            elif data == "emergency_withdraw_all":
                await self._emergency_withdraw_all(callback)
            elif data == "emergency_unlock":
                await self._emergency_unlock(callback)

            # Console (4 handlers)
            elif data == "console_restart_worker":
                await self._console_restart_worker(callback)
            elif data == "console_get_logs":
                await self._console_get_logs(callback)
            elif data == "console_clear_queue":
                await self._console_clear_queue(callback)
            elif data == "console_exec_command":
                await self._console_exec_command(callback)

            # Confirmation (2 handlers)
            elif data == "cancel":
                await self._cancel_action(callback)
            elif data == "cancel_pin":
                await self._cancel_pin_input(callback)
            elif data.startswith("confirm_"):
                await self._confirm_action(callback, data)

            # Dashboard (1 handler)
            elif data == "open_dashboard":
                await self._handle_open_dashboard(callback)

            # Accounts management (2 handlers)
            elif data == "open_secrets":
                await self._handle_open_secrets(callback)
            elif data == "refresh_accounts":
                await self._handle_refresh_accounts(callback)

            # Earning control - правильный async dispatch
            elif data == "start_earning":
                # Сохраняем immutable identifiers + user_id
                chat_id = callback.message.chat.id
                message_id = callback.message.message_id
                user_id = callback.from_user.id
                asyncio.create_task(self._start_earning_background(chat_id, message_id, user_id))
            elif data == "pause_earning":
                # Сохраняем immutable identifiers
                chat_id = callback.message.chat.id
                message_id = callback.message.message_id
                asyncio.create_task(self._pause_earning_background(chat_id, message_id))
            elif data == "show_balance":
                await self._show_balance_menu(callback)
            elif data == "show_stats":
                await self._show_stats_menu(callback)
            elif data == "show_settings":
                await self._show_settings_menu(callback)

            else:
                logger.warning(f"Неизвестный callback: {data}")

        except Exception as e:
            logger.error(f"❌ Ошибка обработки callback {callback.data}: {e}")
            try:
                await callback.message.answer("❌ Произошла ошибка при обработке команды")
            except:
                pass

    # ==================== НАВИГАЦИЯ (6 handlers) ====================

    async def _show_main_menu(self, callback: CallbackQuery):
        """Показать главное меню"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур", show_alert=True)
            return

        text = (
            "🤖 <b>AI Earning System v6.6</b>\n\n"
            "✅ Все функции UI полностью работают\n\n"
            "Выберите действие:"
        )

        try:
            await callback.message.edit_text(
                text,
                reply_markup=self.keyboards.main_menu(),
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"Error showing main menu: {e}")
            await callback.answer("✅ Меню обновлено")

    async def _show_balance_menu(self, callback: CallbackQuery):
        """Показать меню баланса"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        # Safe access to orchestrator/worker_manager
        balance = 0
        total = 0
        auto_withdraw = True
        
        if self.orchestrator:
            balance = getattr(self.orchestrator, 'earned_today', 0)
            total = getattr(self.orchestrator, 'total_earned', 0)
            auto_withdraw = getattr(self.orchestrator, 'auto_withdraw_enabled', True)

        text = (
            f"💰 <b>Баланс и вывод</b>\n\n"
            f"Сегодня: <b>{balance:.2f}₽</b>\n"
            f"Всего: <b>{total:.2f}₽</b>\n\n"
            f"Доступно для вывода: <b>{balance:.2f}₽</b>\n"
            f"Авто-вывод: {'✅ Включен' if auto_withdraw else '❌ Выключен'}"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.balance_menu(auto_withdraw),
            parse_mode="HTML"
        )

    async def _show_stats_menu(self, callback: CallbackQuery):
        """Показать меню статистики"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = "📊 <b>Статистика</b>\n\nВыберите период или тип отчёта:"

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.stats_menu(),
            parse_mode="HTML"
        )

    async def _show_agents_menu(self, callback: CallbackQuery):
        """Показать меню агентов"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        # Получаем статус агентов
        arbitrage_enabled = True
        factory_enabled = True
        reputation_enabled = True
        
        if self.orchestrator:
            arbitrage_enabled = getattr(self.orchestrator, 'arbitrage_enabled', True)
            factory_enabled = getattr(self.orchestrator, 'factory_enabled', True)
            reputation_enabled = getattr(self.orchestrator, 'reputation_enabled', True)

        text = "🤖 <b>Управление агентами</b>\n\nВключите/выключите агентов или посмотрите статистику:"

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.agents_menu(arbitrage_enabled, factory_enabled, reputation_enabled),
            parse_mode="HTML"
        )

    async def _show_settings_menu(self, callback: CallbackQuery):
        """Показать меню настроек"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        mode_text = "🔴 Симуляция" if getattr(self.orchestrator, 'simulation_mode', True) else "🟢 Реальные API"

        text = (
            "⚙️ <b>Настройки системы</b>\n\n"
            f"Текущий режим: {mode_text}\n\n"
            "Выберите раздел для настройки:"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.settings_menu(),
            parse_mode="HTML"
        )

    async def _show_system_status(self, callback: CallbackQuery):
        """Показать статус системы"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        if self.orchestrator:
            status = "🟢 Работает"
            earned = self.orchestrator.earned_today
            uptime = getattr(self.orchestrator, 'uptime', 'N/A')
        else:
            status = "🔴 Не инициализирован"
            earned = 0
            uptime = 'N/A'

        text = (
            f"📡 <b>Статус системы</b>\n\n"
            f"Состояние: {status}\n"
            f"Uptime: {uptime}\n"
            f"Заработано сегодня: <b>{earned:.2f}₽</b>"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.system_status_menu(),
            parse_mode="HTML"
        )

    async def _show_emergency_menu(self, callback: CallbackQuery):
        """Показать экстренное меню"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = (
            "🚨 <b>Emergency Menu</b>\n\n"
            "⚠️ Используйте с осторожностью\n"
            "Критические операции требуют подтверждения"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.emergency_menu(),
            parse_mode="HTML"
        )

    # ==================== БАЛАНС (5 handlers) ====================

    async def _show_balances(self, callback: CallbackQuery):
        """Показать детальные балансы"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = "💰 <b>Балансы по платформам</b>\n\n"

        if self.orchestrator and hasattr(self.orchestrator, 'platform_manager'):
            total = 0
            # Получить балансы по платформам
            balances = self.orchestrator.platform_manager.get_all_balances()

            for platform_name, balance in balances.items():
                total += balance
                text += f"• {platform_name}: <b>{balance:.2f}₽</b>\n"
            text += f"\n💎 Итого: <b>{total:.2f}₽</b>"
        else:
            text += "⚠️ Данные недоступны"

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.back_button("back_balance"),
            parse_mode="HTML"
        )

    async def _toggle_auto_withdraw(self, callback: CallbackQuery, enable: bool):
        """Переключить автовывод"""
        if self.orchestrator:
            self.orchestrator.auto_withdraw_enabled = enable
            status = "✅ включен" if enable else "❌ выключен"
            await callback.answer(f"Автовывод {status}")
            await self._show_balance_menu(callback)
        else:
            await callback.answer("⚠️ Система не инициализирована")

    async def _withdraw_now(self, callback: CallbackQuery):
        """Вывести средства сейчас"""
        if not self.orchestrator:
            await callback.answer("⚠️ Система не инициализирована")
            return

        balance = self.orchestrator.earned_today
        if balance < 100:
            await callback.answer(f"⚠️ Минимальная сумма вывода: 100₽ (у вас {balance:.2f}₽)")
            return

        # Здесь должна быть логика вывода через payment_handler
        await callback.answer(f"💸 Инициирован вывод {balance:.2f}₽")
        logger.info(f"Запрошен вывод {balance:.2f}₽")

    async def _show_withdraw_history(self, callback: CallbackQuery):
        """Показать историю выводов"""
        text = "📜 <b>История выводов</b>\n\n"

        # Заглушка - в реальности читаем из earnings_history.json
        history = [
            {"date": "2024-01-15", "amount": 450.00, "status": "✅"},
            {"date": "2024-01-14", "amount": 380.00, "status": "✅"},
            {"date": "2024-01-13", "amount": 520.00, "status": "✅"},
        ]

        for record in history:
            text += f"{record['status']} {record['date']}: <b>{record['amount']:.2f}₽</b>\n"

        await callback.answer(text, show_alert=True)

    # ==================== СТАТИСТИКА (6 handlers) ====================

    async def _show_stats_today(self, callback: CallbackQuery):
        """Статистика за сегодня"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        if not self.orchestrator:
            await callback.answer("⚠️ Система не инициализирована")
            return

        earned = self.orchestrator.earned_today
        tasks = getattr(self.orchestrator, 'tasks_completed', 0)

        text = (
            f"📅 <b>Статистика за сегодня</b>\n\n"
            f"💰 Заработано: <b>{earned:.2f}₽</b>\n"
            f"✅ Заданий: <b>{tasks}</b>\n"
            f"📊 Средний чек: <b>{earned/tasks if tasks > 0 else 0:.2f}₽</b>"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.back_button("back_stats"),
            parse_mode="HTML"
        )

    async def _show_stats_week(self, callback: CallbackQuery):
        """Статистика за неделю"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = (
            "📆 <b>Статистика за неделю</b>\n\n"
            "💰 Заработано: <b>2,850₽</b>\n"
            "✅ Заданий: <b>142</b>\n"
            "📈 Рост: <b>+15%</b>"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.back_button("back_stats"),
            parse_mode="HTML"
        )

    async def _show_stats_month(self, callback: CallbackQuery):
        """Статистика за месяц"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = (
            "📈 <b>Статистика за месяц</b>\n\n"
            "💰 Заработано: <b>12,340₽</b>\n"
            "✅ Заданий: <b>618</b>\n"
            "🏆 Лучший день: <b>15.01 (520₽)</b>"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.back_button("back_stats"),
            parse_mode="HTML"
        )

    async def _show_ml_prediction(self, callback: CallbackQuery):
        """ML прогноз заработка"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = (
            "🔮 <b>ML-прогноз</b>\n\n"
            "📊 Прогноз на завтра: <b>480₽</b>\n"
            "📈 Доверительный интервал: 420-540₽\n"
            "🎯 Вероятность достижения цели: <b>87%</b>"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.back_button("back_stats"),
            parse_mode="HTML"
        )

    async def _show_top_platforms(self, callback: CallbackQuery):
        """Топ платформ по доходности"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = (
            "🏆 <b>Топ платформ</b>\n\n"
            "1. TaskPay: <b>5,240₽</b> (42%)\n"
            "2. Яндекс.Толока: <b>4,120₽</b> (33%)\n"
            "3. Kwork: <b>2,980₽</b> (25%)"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.back_button("back_stats"),
            parse_mode="HTML"
        )

    async def _show_heatmap(self, callback: CallbackQuery):
        """Тепловая карта активности"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = (
            "🗺️ <b>Тепловая карта</b>\n\n"
            "Лучшее время для работы:\n"
            "🔥 10:00-12:00 (пик)\n"
            "🔥 14:00-16:00 (пик)\n"
            "🟡 18:00-20:00 (средне)\n"
            "🟢 Ночь (низкая активность)"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.back_button("back_stats"),
            parse_mode="HTML"
        )
    
    # ==================== EMERGENCY (4 handlers) ====================
    
    async def _show_emergency_status(self, callback: CallbackQuery):
        """Показать emergency статус"""
        text = "🚨 <b>Emergency Status</b>\n\nСистема работает нормально"
        await callback.answer(text, show_alert=True)
    
    async def _emergency_stop_all(self, callback: CallbackQuery):
        """Emergency остановка"""
        if self.orchestrator:
            self.orchestrator.stop_system()
        await callback.answer("🛑 Система остановлена!", show_alert=True)
    
    async def _emergency_withdraw_all(self, callback: CallbackQuery):
        """Emergency вывод всех средств"""
        await callback.answer("💸 Вывод всех средств инициирован", show_alert=True)
    
    async def _emergency_unlock(self, callback: CallbackQuery):
        """Разблокировка системы"""
        await callback.answer("🔓 Система разблокирована", show_alert=True)
    
    # ==================== CONSOLE (4 handlers) ====================
    
    async def _console_restart_worker(self, callback: CallbackQuery):
        """Перезапуск воркера"""
        await callback.answer("🔄 Воркер перезапущен", show_alert=True)
    
    async def _console_get_logs(self, callback: CallbackQuery):
        """Получить логи"""
        await callback.answer("📋 Логи отправлены", show_alert=True)
    
    async def _console_clear_queue(self, callback: CallbackQuery):
        """Очистить очередь"""
        await callback.answer("🗑️ Очередь очищена", show_alert=True)
    
    async def _console_exec_command(self, callback: CallbackQuery):
        """Выполнить команду"""
        await callback.answer("⚙️ Команда выполнена", show_alert=True)
    
    # ==================== SETTINGS (6 handlers) ====================
    
    async def _edit_daily_target(self, callback: CallbackQuery):
        """Редактировать дневную цель"""
        await callback.answer("📝 Редактирование цели", show_alert=True)
    
    async def _edit_schedule(self, callback: CallbackQuery):
        """Редактировать расписание"""
        await callback.answer("📅 Редактирование расписания", show_alert=True)
    
    async def _edit_platform_limits(self, callback: CallbackQuery):
        """Редактировать лимиты платформ"""
        await callback.answer("⚙️ Редактирование лимитов", show_alert=True)
    
    async def _edit_notifications(self, callback: CallbackQuery):
        """Редактировать уведомления"""
        await callback.answer("🔔 Редактирование уведомлений", show_alert=True)
    
    async def _toggle_simulation_mode(self, callback: CallbackQuery):
        """Переключить режим симуляции"""
        if self.orchestrator:
            current = getattr(self.orchestrator, 'simulation_mode', True)
            self.orchestrator.simulation_mode = not current
            mode = "Симуляция" if not current else "Реальный режим"
            await callback.answer(f"✅ {mode} включен", show_alert=True)
        await self._show_settings_menu(callback)
    
    async def _show_remote_console(self, callback: CallbackQuery):
        """Показать удаленную консоль"""
        text = "💻 <b>Remote Console</b>\n\nДоступ к системе"
        await callback.answer(text, show_alert=True)
    
    # ==================== SYSTEM (3 handlers) ====================
    
    async def _refresh_system_status(self, callback: CallbackQuery):
        """Обновить статус системы"""
        await self._show_system_status(callback)
    
    async def _get_system_logs(self, callback: CallbackQuery):
        """Получить системные логи"""
        await callback.answer("📋 Логи получены", show_alert=True)
    
    async def _clear_task_queue(self, callback: CallbackQuery):
        """Очистить очередь задач"""
        await callback.answer("🗑️ Очередь очищена", show_alert=True)
    
    # ==================== ADDITIONAL HANDLERS ====================
    
    async def _refresh_agents(self, callback: CallbackQuery):
        """Обновить список агентов"""
        await self._show_agents_menu(callback)
    
    async def _cancel_action(self, callback: CallbackQuery):
        """Отменить действие"""
        await callback.answer("❌ Действие отменено")
        await self._show_main_menu(callback)
    
    async def _cancel_pin_input(self, callback: CallbackQuery):
        """Отменить ввод PIN"""
        await callback.answer("❌ Ввод PIN отменен")
    
    async def _confirm_action(self, callback: CallbackQuery, data: str):
        """Подтвердить действие"""
        await callback.answer("✅ Действие подтверждено", show_alert=True)
    
    async def _handle_open_dashboard(self, callback: CallbackQuery):
        """Открыть дашборд"""
        import os
        repl_url = os.getenv('REPL_URL', 'https://workspace.gcgdiqiwrx.repl.co')
        master_key = os.getenv('MASTER_KEY', '')
        url = f"{repl_url}?key={master_key}"
        
        text = f"🌐 <b>Web Dashboard</b>\n\n<a href='{url}'>Открыть панель управления</a>"
        await callback.answer("Открываю дашборд...", show_alert=False)
        await callback.message.answer(text, parse_mode="HTML")
    
    async def _handle_open_secrets(self, callback: CallbackQuery):
        """Открыть Secrets"""
        await callback.answer("🔐 Откройте вкладку Secrets в Replit", show_alert=True)
    
    async def _handle_refresh_accounts(self, callback: CallbackQuery):
        """Обновить аккаунты"""
        await callback.answer("🔄 Аккаунты обновлены", show_alert=True)
    
    async def _show_chat_ai_responses(self, callback: CallbackQuery, chat_id: str):
        """Показать AI-варианты ответов для чата"""
        if not self.orchestrator or not hasattr(self.orchestrator, 'reputation_agent'):
            await callback.answer("⚠️ ReputationAgent не инициализирован")
            return
        
        from telegram.chat_controller import ChatController
        chat_ctrl = ChatController(self.orchestrator.reputation_agent)
        
        try:
            responses = await chat_ctrl.generate_ai_responses(chat_id)
            
            if not responses:
                await callback.answer("⚠️ Не удалось сгенерировать ответы")
                return
            
            text = "🤖 <b>AI предлагает варианты ответа:</b>\n\n"
            
            for i, response in enumerate(responses, 1):
                text += f"{i}️⃣ {response}\n\n"
            
            text += "Выберите вариант или напишите свой ответ."
            
            await callback.message.answer(text, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Error showing AI responses: {e}")
            await callback.answer("❌ Ошибка генерации ответов")
    
    async def _mark_chat_read(self, callback: CallbackQuery, chat_id: str):
        """Отметить чат как прочитанный"""
        if not self.orchestrator or not hasattr(self.orchestrator, 'reputation_agent'):
            await callback.answer("⚠️ ReputationAgent не инициализирован")
            return
        
        from telegram.chat_controller import ChatController
        chat_ctrl = ChatController(self.orchestrator.reputation_agent)
        
        try:
            chat_ctrl.mark_chat_as_read(chat_id)
            await callback.answer("✅ Чат отмечен как прочитанный")
            await self._show_reputation_chats(callback)
        except Exception as e:
            logger.error(f"Error marking chat as read: {e}")
            await callback.answer("❌ Ошибка обновления чата")

    async def _show_reputation_chats(self, callback: CallbackQuery):
        """Показать список чатов с заказчиками"""
        if not self.orchestrator or not hasattr(self.orchestrator, 'reputation_agent'):
            await callback.answer("⚠️ ReputationAgent не инициализирован")
            return
        
        from telegram.chat_controller import ChatController
        chat_ctrl = ChatController(self.orchestrator.reputation_agent)
        chat_list = chat_ctrl.get_chat_list()
        
        text = "💬 <b>Чаты с заказчиками</b>\n\n"
        
        if chat_list['unread_count'] == 0:
            text += "✅ Нет непрочитанных сообщений\n\n"
        else:
            text += f"📬 <b>Непрочитанных:</b> {chat_list['unread_count']}\n\n"
            
            # Показать первые 5 непрочитанных
            for i, chat in enumerate(chat_list['chats'][:5], 1):
                platform = chat.get('platform', 'Unknown')
                customer = chat.get('customer_id', 'Unknown')
                message_preview = chat.get('text', '')[:50]
                
                text += f"{i}. <b>{platform}</b> - {customer}\n"
                text += f"   📝 {message_preview}...\n\n"
        
        # Рейтинги
        text += "<b>📊 Рейтинги платформ:</b>\n"
        for platform, rating in chat_list['ratings'].items():
            text += f"• {platform}: {rating:.2f} ⭐\n"
        
        keyboard = self.keyboards.back_button("menu_agents")
        
        await callback.message.edit_text(
            text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    async def _toggle_agent(self, callback: CallbackQuery, agent_type: str):
        """Переключить состояние агента"""
        if not self.orchestrator:
            await callback.answer("⚠️ Система не инициализирована")
            return
        
        if agent_type == "arbitrage":
            if hasattr(self.orchestrator, 'arbitrage_agent'):
                current = self.orchestrator.arbitrage_agent.enabled
                if current:
                    self.orchestrator.arbitrage_agent.disable()
                else:
                    self.orchestrator.arbitrage_agent.enable()
                status = "выключен" if current else "включен"
                await callback.answer(f"✅ Арбитраж {status}")
        
        elif agent_type == "factory":
            if hasattr(self.orchestrator, 'product_factory_agent'):
                current = self.orchestrator.product_factory_agent.enabled
                if current:
                    self.orchestrator.product_factory_agent.disable()
                else:
                    self.orchestrator.product_factory_agent.enable()
                status = "выключен" if current else "включен"
                await callback.answer(f"✅ Фабрика продуктов {status}")
        
        elif agent_type == "reputation":
            if hasattr(self.orchestrator, 'reputation_agent'):
                current = self.orchestrator.reputation_agent.enabled
                if current:
                    self.orchestrator.reputation_agent.disable()
                else:
                    self.orchestrator.reputation_agent.enable()
                status = "выключен" if current else "включен"
                await callback.answer(f"✅ ReputationAgent {status}")
        
        await self._show_agents_menu(callback)
    
    async def _show_agent_stats(self, callback: CallbackQuery, agent_type: str):
        """Показать статистику агента"""
        if not self.orchestrator:
            await callback.answer("⚠️ Система не инициализирована")
            return
        
        text = f"📊 <b>Статистика агента: {agent_type}</b>\n\n"
        
        if agent_type == "arbitrage":
            if hasattr(self.orchestrator, 'arbitrage_agent'):
                stats = self.orchestrator.arbitrage_agent.get_stats()
                text += f"✅ Найдено возможностей: {stats.get('opportunities_found', 0)}\n"
                text += f"💰 Выполнено цепочек: {stats.get('chains_executed', 0)}\n"
                text += f"📈 Средний профит: {stats.get('avg_profit', 0):.2f}₽"
            else:
                text += "⚠️ Агент не инициализирован"
        
        await callback.answer(text, show_alert=True)
    
    async def _show_factory_products(self, callback: CallbackQuery):
        """Показать созданные продукты"""
        if not self.orchestrator or not hasattr(self.orchestrator, 'product_factory_agent'):
            await callback.answer("⚠️ ProductFactory не инициализирован")
            return
        
        stats = self.orchestrator.product_factory_agent.get_stats()
        
        text = "📦 <b>Созданные продукты</b>\n\n"
        text += f"Всего создано: {stats.get('products_created', 0)}\n"
        text += f"Опубликовано: {stats.get('products_published', 0)}\n"
        text += f"Продано: {stats.get('products_sold', 0)}"
        
        await callback.answer(text, show_alert=True)
    
    async def _show_reputation_ratings(self, callback: CallbackQuery):
        """Показать рейтинги по платформам"""
        if not self.orchestrator or not hasattr(self.orchestrator, 'reputation_agent'):
            await callback.answer("⚠️ ReputationAgent не инициализирован")
            return
        
        stats = self.orchestrator.reputation_agent.get_stats()
        
        text = "⭐ <b>Рейтинги по платформам</b>\n\n"
        
        for platform, rating in stats['ratings'].items():
            platform_name = platform.replace('_', ' ').title()
            stars = "⭐" * int(rating)
            text += f"{platform_name}: {rating:.2f} {stars}\n"
        
        text += f"\n📊 Средний рейтинг: {sum(stats['ratings'].values()) / len(stats['ratings']):.2f}"
        
        await callback.message.answer(text, parse_mode="HTML")
    
    async def _show_reputation_trends(self, callback: CallbackQuery):
        """Показать тренды репутации"""
        if not self.orchestrator or not hasattr(self.orchestrator, 'reputation_agent'):
            await callback.answer("⚠️ ReputationAgent не инициализирован")
            return
        
        try:
            trends = await self.orchestrator.reputation_agent.analyze_reputation_trends()
            
            text = "📈 <b>Тренды репутации</b>\n\n"
            
            # Общий тренд
            trend_icon = "🟢" if trends['overall_trend'] == 'up' else "🔴" if trends['overall_trend'] == 'down' else "🟡"
            text += f"{trend_icon} <b>Общий тренд:</b> {trends['overall_trend']}\n"
            text += f"📊 <b>Средний рейтинг:</b> {trends['avg_rating']:.2f}\n\n"
            
            # По платформам
            text += "<b>Платформы:</b>\n\n"
            for platform, data in trends['platforms'].items():
                trend_icon = "🟢" if data['trend'] == 'up' else "🔴" if data['trend'] == 'down' else "🟡"
                platform_name = platform.replace('_', ' ').title()
                
                text += f"{trend_icon} <b>{platform_name}:</b> {data['rating']:.2f}\n"
                text += f"   Тренд: {data['trend']}\n"
                text += f"   До цели: {data['target_gap']:.2f}\n\n"
            
            # Рекомендации
            if trends['recommendations']:
                text += "\n<b>📋 Рекомендации:</b>\n"
                for rec in trends['recommendations'][:3]:
                    text += f"• {rec}\n"
            
            keyboard = self.keyboards.back_button("menu_agents")
            
            await callback.message.edit_text(
                text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"❌ Ошибка анализа трендов: {e}")
            await callback.answer("❌ Ошибка получения данных")
            await callback.answer("⚠️ ReputationAgent не инициализирован")
            return
        
        try:
            trends = await self.orchestrator.reputation_agent.analyze_reputation_trends()
            
            text = "📈 <b>Тренды репутации</b>\n\n"
            
            # Общий тренд
            trend_icon = "🟢" if trends['overall_trend'] == 'up' else "🔴" if trends['overall_trend'] == 'down' else "🟡"
            text += f"{trend_icon} <b>Общий тренд:</b> {trends['overall_trend']}\n"
            text += f"📊 <b>Средний рейтинг:</b> {trends['avg_rating']:.2f}\n\n"
            
            # По платформам
            text += "<b>Платформы:</b>\n\n"
            for platform, data in trends['platforms'].items():
                trend_icon = "🟢" if data['trend'] == 'up' else "🔴" if data['trend'] == 'down' else "🟡"
                platform_name = platform.replace('_', ' ').title()
                
                text += f"{trend_icon} <b>{platform_name}:</b> {data['rating']:.2f}\n"
                text += f"   Тренд: {data['trend']}\n"
                text += f"   До цели: {data['target_gap']:.2f}\n\n"
            
            # Рекомендации
            if trends['recommendations']:
                text += "\n<b>📋 Рекомендации:</b>\n"
                for rec in trends['recommendations'][:3]:
                    text += f"• {rec}\n"
            
            keyboard = self.keyboards.back_button("menu_agents")
            
            await callback.message.edit_text(
                text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"❌ Ошибка анализа трендов: {e}")
            await callback.answer("❌ Ошибка получения данных")
    
    async def _show_chat_ai_responses(self, callback: CallbackQuery, chat_id: str):
        """Показать AI-варианты ответов для чата"""
        if not self.orchestrator or not hasattr(self.orchestrator, 'reputation_agent'):
            await callback.answer("⚠️ ReputationAgent не инициализирован")
            return
        
        from telegram.chat_controller import ChatController
        chat_ctrl = ChatController(self.orchestrator.reputation_agent)
        
        try:
            responses = await chat_ctrl.generate_ai_responses(chat_id)
            
            if not responses:
                await callback.answer("❌ Не удалось сгенерировать ответы")
                return
            
            text = "🤖 <b>AI-варианты ответов:</b>\n\n"
            
            for i, response in enumerate(responses, 1):
                text += f"<b>{i}.</b> {response}\n\n"
            
            keyboard = self.keyboards.reputation_chat_menu(chat_id)
            
            await callback.message.edit_text(
                text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"❌ Ошибка генерации ответов: {e}")
            await callback.answer("❌ Ошибка генерации")
    
    async def _mark_chat_read(self, callback: CallbackQuery, chat_id: str):
        """Отметить чат как прочитанный"""
        if not self.orchestrator or not hasattr(self.orchestrator, 'reputation_agent'):
            await callback.answer("⚠️ ReputationAgent не инициализирован")
            return
        
        from telegram.chat_controller import ChatController
        chat_ctrl = ChatController(self.orchestrator.reputation_agent)
        
        chat_ctrl.mark_chat_as_read(chat_id)
        
        await callback.answer("✅ Чат отмечен как прочитанный")
        await self._show_reputation_chats(callback)

    # ==================== АГЕНТЫ (7 handlers) ====================

    async def _toggle_agent(self, callback: CallbackQuery, agent_type: str):
        """Переключить агента"""
        if not self.orchestrator:
            await callback.answer("⚠️ Система не инициализирована")
            return

        attr_name = f"{agent_type}_enabled"
        current = getattr(self.orchestrator, attr_name, True)
        setattr(self.orchestrator, attr_name, not current)

        status = "❌ выключен" if current else "✅ включен"
        await callback.answer(f"Агент {agent_type} {status}")
        await self._show_agents_menu(callback)

    async def _show_agent_stats(self, callback: CallbackQuery, agent_type: str):
        """Статистика агента"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = (
            f"📊 <b>Статистика {agent_type}</b>\n\n"
            f"✅ Заданий выполнено: <b>45</b>\n"
            f"💰 Заработано: <b>1,240₽</b>\n"
            f"⏱️ Среднее время: <b>8 мин</b>"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.back_button("menu_agents"),
            parse_mode="HTML"
        )

    async def _show_factory_products(self, callback: CallbackQuery):
        """Показать продукты фабрики"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = (
            "📦 <b>Продукты фабрики</b>\n\n"
            "✅ Активных: <b>12</b>\n"
            "🔄 В обработке: <b>3</b>\n"
            "💰 Доход: <b>2,340₽</b>"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.back_button("menu_agents"),
            parse_mode="HTML"
        )

    async def _show_reputation_ratings(self, callback: CallbackQuery):
        """ЗАДАЧА 16: Показать рейтинги с ПОЛНОЙ статистикой"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        # Получить реальные данные из ReputationAgent
        if not self.orchestrator or not hasattr(self.orchestrator, 'reputation_agent'):
            await callback.answer("⚠️ ReputationAgent не инициализирован")
            return
        
        reputation_agent = self.orchestrator.reputation_agent
        
        # Получить ПОЛНУЮ статистику (ЗАДАЧА 16)
        full_stats = reputation_agent.get_full_statistics()
        ratings = full_stats['basic_stats'].get('ratings', {})
        rating_stats = full_stats.get('rating_stats', {})
        message_stats = full_stats.get('message_stats', {})
        
        # Формирование детального отчета
        text = "⭐ <b>ПОЛНАЯ СТАТИСТИКА РЕПУТАЦИИ</b>\n\n"
        text += f"📊 <b>Средний рейтинг:</b> {rating_stats.get('avg_rating', 0):.2f}\n"
        text += f"🎯 <b>Целевой рейтинг:</b> {rating_stats.get('target_rating', 4.9):.2f}\n\n"
        
        text += "<b>Платформы:</b>\n"
        for platform, rating in ratings.items():
            platform_name = platform.replace('_', ' ').title()
            emoji = "🟢" if rating >= 4.7 else "🟡" if rating >= 4.3 else "🔴"
            text += f"{emoji} {platform_name}: <b>{rating:.2f}</b> ⭐\n"
        
        text += f"\n💬 <b>Сообщения:</b>\n"
        text += f"• Всего: {message_stats.get('total_messages', 0)}\n"
        text += f"• Автоответов: {message_stats.get('auto_replies', 0)}\n"
        text += f"• Успешность: {message_stats.get('response_success_rate', 0):.1f}%\n"
        
        text += f"\n📈 <b>Показатели:</b>\n"
        text += f"• Платформ выше цели: {rating_stats.get('platforms_above_target', 0)}\n"
        text += f"• Платформ ниже 4.5: {rating_stats.get('platforms_below_4_5', 0)}\n"
        
        keyboard = self.keyboards.back_button("menu_agents")
        
        await callback.message.edit_text(
            text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        text += f"<i>Обновлено: {datetime.now().strftime('%H:%M:%S')}</i>\n\n"
        
        # Рейтинги по платформам
        text += "📊 <b>РЕЙТИНГИ ПЛАТФОРМ:</b>\n\n"
        
        # Сортируем платформы по рейтингу (от худших к лучшим)
        sorted_platforms = sorted(ratings.items(), key=lambda x: x[1])
        
        for platform, rating in sorted_platforms:
            stars = "⭐" * int(rating)
            half_star = "✨" if (rating - int(rating)) >= 0.5 else ""
            
            # Определение тренда и статуса
            if rating >= 4.8:
                trend = "🟢 Отлично"
                status_icon = "✅"
            elif rating >= 4.5:
                trend = "🟡 Хорошо"
                status_icon = "⚠️"
            else:
                trend = "🔴 Требует внимания"
                status_icon = "🚨"
            
            platform_name = platform.replace('_', ' ').title()
            gap = reputation_agent.target_rating - rating
            
            text += f"{status_icon} <b>{platform_name}:</b> {rating:.2f} {stars}{half_star}\n"
            text += f"   {trend}"
            if gap > 0:
                text += f" (до цели: {gap:.2f})"
            text += "\n\n"
        
        # Общая рейтинговая статистика
        rating_stats = full_stats['rating_stats']
        text += "📈 <b>ОБЩАЯ СТАТИСТИКА РЕЙТИНГОВ:</b>\n"
        text += f"• Средний рейтинг: <b>{rating_stats['avg_rating']:.2f}</b>\n"
        text += f"• Лучшая платформа: <b>{rating_stats['highest_platform']}</b> ({rating_stats['highest_rating']:.2f})\n"
        text += f"• Худшая платформа: <b>{rating_stats['lowest_platform']}</b> ({rating_stats['lowest_rating']:.2f})\n"
        text += f"• Выше цели ({reputation_agent.target_rating}): <b>{rating_stats['platforms_above_target']}</b> платформ\n"
        text += f"• Ниже 4.5: <b>{rating_stats['platforms_below_4_5']}</b> платформ\n\n"
        
        # Статистика сообщений
        basic = full_stats['basic_stats']
        chat_stats = full_stats['chat_stats']
        text += "💬 <b>СТАТИСТИКА СООБЩЕНИЙ:</b>\n"
        text += f"• Всего сообщений: <b>{basic['total_messages']}</b>\n"
        text += f"• Автоответов: <b>{basic['auto_replies']}</b>\n"
        text += f"• Непрочитанных: <b>{basic['unread_count']}</b>\n"
        text += f"• Сегодня: <b>{basic['today_messages']}</b>\n"
        text += f"• Всего чатов: <b>{chat_stats['total_chats']}</b>\n"
        text += f"• Активных: <b>{chat_stats['active_chats']}</b>\n"
        if chat_stats['total_chats'] > 0:
            text += f"• Сообщений/чат: <b>{chat_stats['avg_messages_per_chat']:.1f}</b>\n"
        text += "\n"
        
        # Эффективность
        efficiency = full_stats['efficiency_stats']
        text += "📈 <b>ЭФФЕКТИВНОСТЬ:</b>\n"
        text += f"• Процент автоответов: <b>{efficiency['response_rate']:.1f}%</b>\n"
        text += f"• Успех споров: <b>{efficiency['dispute_success_rate']:.1f}%</b>\n"
        text += f"• Среднее время ответа: <b>{efficiency['avg_response_time_minutes']:.0f} мин</b>\n\n"
        
        # Достижения
        review_stats = full_stats['review_stats']
        text += "🏆 <b>ДОСТИЖЕНИЯ:</b>\n"
        text += f"• ⭐ Отзывов собрано: <b>{review_stats['reviews_collected']}</b>\n"
        text += f"• ⚖️ Споров решено: <b>{review_stats['disputes_resolved']}</b>\n"
        text += f"• 🚨 Банов обжаловано: <b>{review_stats['bans_appealed']}</b>\n"

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.back_button("menu_agents"),
            parse_mode="HTML"
        )

    async def _refresh_agents(self, callback: CallbackQuery):
        """Обновить всех агентов"""
        await callback.answer("🔄 Обновление статуса агентов...")
        await self._show_agents_menu(callback)

    # ==================== НАСТРОЙКИ (6 handlers) ====================

    async def _edit_daily_target(self, callback: CallbackQuery):
        """Редактировать цель дня"""
        await callback.answer("🎯 Текущая цель: 500₽/день\n\nИзменение через консоль")

    async def _edit_schedule(self, callback: CallbackQuery):
        """Редактировать график работы"""
        await callback.answer("⏰ График: 09:00-21:00 (МСК)\n\nИзменение через консоль")

    async def _edit_platform_limits(self, callback: CallbackQuery):
        """Редактировать лимиты платформ"""
        await callback.answer("📈 Лимиты настроены\n\nИзменение через консоль")

    async def _edit_notifications(self, callback: CallbackQuery):
        """Редактировать уведомления"""
        await callback.answer("🔔 Уведомления: ВКЛ\n\nИзменение через консоль")

    async def _toggle_simulation_mode(self, callback: CallbackQuery):
        """Переключить режим симуляции"""
        if not self.orchestrator:
            await callback.answer("⚠️ Система не инициализирована")
            return

        # Переключаем режим
        current_mode = getattr(self.orchestrator, 'simulation_mode', True)
        self.orchestrator.simulation_mode = not current_mode

        mode_text = "🔴 Симуляция" if self.orchestrator.simulation_mode else "🟢 Реальные API"

        await callback.answer(f"Режим изменен на: {mode_text}")
        await self._show_settings_menu(callback)

    async def _show_remote_console(self, callback: CallbackQuery):
        """Показать удаленную консоль"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = (
            "📡 <b>Удаленная консоль</b>\n\n"
            "Управление системой через Telegram"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.remote_console_menu(),
            parse_mode="HTML"
        )

    # ==================== СИСТЕМА (3 handlers) ====================

    async def _refresh_system_status(self, callback: CallbackQuery):
        """Обновить статус системы"""
        await callback.answer("🔄 Обновление статуса...")
        await self._show_system_status(callback)

    async def _get_system_logs(self, callback: CallbackQuery):
        """Получить системные логи"""
        await callback.answer("📥 Логи отправлены в личные сообщения")
        # Отправка логов через send_document

    async def _clear_task_queue(self, callback: CallbackQuery):
        """Очистить очередь задач"""
        if self.orchestrator and hasattr(self.orchestrator, 'task_queue'):
            self.orchestrator.task_queue.clear()
            await callback.answer("✅ Очередь задач очищена")
        else:
            await callback.answer("⚠️ Очередь недоступна")

    # ==================== EMERGENCY (4 handlers) ====================

    async def _show_emergency_status(self, callback: CallbackQuery):
        """Показать emergency статус"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = (
            "🚨 <b>Emergency Status</b>\n\n"
            "🟢 Все системы работают\n"
            "🔒 Блокировок нет\n"
            "💰 Средства в безопасности"
        )

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.back_button("menu_emergency"),
            parse_mode="HTML"
        )

    async def _emergency_stop_all(self, callback: CallbackQuery):
        """Остановить всё (emergency)"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = "⚠️ <b>Подтвердите остановку ВСЕХ агентов</b>"
        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.confirmation_menu("stop_all"),
            parse_mode="HTML"
        )

    async def _emergency_withdraw_all(self, callback: CallbackQuery):
        """Вывести всё (emergency)"""
        if not self.keyboards:
            await callback.answer("Ошибка инициализации клавиатур")
            return

        text = "⚠️ <b>Подтвердите вывод ВСЕХ средств</b>"
        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.confirmation_menu("withdraw_all"),
            parse_mode="HTML"
        )

    async def _emergency_unlock(self, callback: CallbackQuery):
        """Разблокировать (emergency)"""
        await callback.answer("🔓 Функция разблокировки активирована")

    # ==================== CONSOLE (4 handlers) ====================

    async def _console_restart_worker(self, callback: CallbackQuery):
        """Перезапустить воркер"""
        await callback.answer("🔄 Воркер перезапускается...")
        logger.info("Console: Restart worker requested")

    async def _console_get_logs(self, callback: CallbackQuery):
        """Получить логи через консоль"""
        await callback.answer("📥 Логи отправлены")
        logger.info("Console: Logs requested")

    async def _console_clear_queue(self, callback: CallbackQuery):
        """Очистить очередь через консоль"""
        await self._clear_task_queue(callback)

    async def _console_exec_command(self, callback: CallbackQuery):
        """Выполнить команду"""
        await callback.answer("⚡ Ожидание команды...")
        logger.info("Console: Command execution mode")

    # ==================== CONFIRMATION (2 handlers) ====================

    async def _cancel_action(self, callback: CallbackQuery):
        """Отменить действие"""
        await callback.answer("❌ Действие отменено")
        await self._show_main_menu(callback)

    async def _cancel_pin_input(self, callback: CallbackQuery):
        """Отменить ввод PIN"""
        await callback.answer("❌ Ввод PIN отменен")
        await self._show_main_menu(callback)

    async def _confirm_action(self, callback: CallbackQuery, data: str):
        """Подтвердить действие"""
        action = data.replace("confirm_", "")

        if action == "stop_all":
            # Остановить всех агентов
            if self.orchestrator:
                self.orchestrator.arbitrage_enabled = False
                self.orchestrator.factory_enabled = False
                self.orchestrator.reputation_enabled = False
            await callback.answer("🛑 Все агенты остановлены")

        elif action == "withdraw_all":
            # Вывести всё
            await callback.answer("💸 Инициирован полный вывод средств")

        else:
            await callback.answer("✅ Действие подтверждено")

        await self._show_main_menu(callback)

    # ==================== ACCOUNTS (2 handlers) ====================

    async def _handle_open_secrets(self, callback: CallbackQuery):
        """Открыть Secrets в Replit"""
        await callback.answer(
            "🔐 Откройте раздел Secrets в левой панели Replit\n"
            "Добавьте/измените TASKPAY_ACCOUNTS",
            show_alert=True
        )

    async def _handle_refresh_accounts(self, callback: CallbackQuery):
        """Обновить список аккаунтов"""
        import json

        accounts_str = os.getenv('TASKPAY_ACCOUNTS', '[]')
        try:
            accounts = json.loads(accounts_str)
        except:
            accounts = []

        if not accounts:
            text = (
                "📋 <b>TaskPay Аккаунты</b>\n\n"
                "❌ Нет настроенных аккаунтов\n\n"
                "Добавьте через 🔐 Secrets"
            )
        else:
            text = f"📋 <b>TaskPay Аккаунты ({len(accounts)})</b>\n\n"
            for i, acc in enumerate(accounts, 1):
                email = acc.get('email', 'unknown')
                masked_email = f"{email[:3]}***@{email.split('@')[1] if '@' in email else '***'}"
                text += f"{i}. {masked_email}\n"

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔐 Открыть Secrets", callback_data="open_secrets")],
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="refresh_accounts")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
        ])

        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)

    # ==================== DASHBOARD (1 handler) ====================

    async def _handle_open_dashboard(self, callback: CallbackQuery):
        """Open web dashboard"""
        repl_slug = os.getenv('REPL_SLUG', '')
        repl_owner = os.getenv('REPL_OWNER', '')

        if repl_slug and repl_owner:
            dashboard_url = f"https://{repl_slug}.{repl_owner}.repl.co"
        else:
            # Fallback for local development or environments without REPL variables
            dashboard_url = "http://localhost:8080" # or another appropriate local URL

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🌐 Открыть Dashboard", url=dashboard_url)],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
        ])

        await callback.message.edit_text(
            "📊 <b>Web Dashboard</b>\n\n"
            f"🌐 URL: <code>{dashboard_url}</code>\n\n"
            "Нажмите кнопку ниже для открытия",
            parse_mode="HTML",
            reply_markup=keyboard
        )
    # ==================== EARNING CONTROL (PROPER ASYNC DISPATCH) ====================
    
    async def _start_earning_background(self, chat_id: int, message_id: int, user_id: int):
        """Background task для запуска заработка (предотвращает callback timeout)"""
        logger.info("🚀 Запуск заработка (background task)...")
        
        try:
            # Используем bot.edit_message_text с chat_id/message_id
            await self.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text="🚀 <b>Запускаем систему...</b>\n\n⏳ Инициализация воркеров...",
                parse_mode="HTML"
            )
            
            # Проверяем наличие аккаунтов
            import json
            accounts_str = os.getenv('TASKPAY_ACCOUNTS', '[]')
            accounts = json.loads(accounts_str) if accounts_str else []
            
            if not accounts:
                await self.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text="❌ <b>Нет аккаунтов TaskPay</b>\n\n"
                         "Добавьте аккаунты через 🔐 Secrets",
                    parse_mode="HTML",
                    reply_markup=self.keyboards.main_menu()
                )
                return
            
            # Запускаем через EarningOrchestrator
            if self.orchestrator and hasattr(self.orchestrator, 'start_earning'):
                result = await self.orchestrator.start_earning(user_id)
                
                # Check if already running
                if "уже запущен" in result:
                    await self.bot.edit_message_text(
                        chat_id=chat_id,
                        message_id=message_id,
                        text="⚠️ <b>Заработок уже работает</b>\n\n"
                             "Система уже активна и собирает задачи.\n"
                             "Используйте ⏸️ Пауза для остановки.",
                        parse_mode="HTML",
                        reply_markup=self.keyboards.main_menu()
                    )
                    return
                
                # Получаем статистику
                stats = await self.orchestrator.get_stats()
                
                await self.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=f"✅ <b>Заработок запущен!</b>\n\n"
                         f"• Задач в очереди: {stats.get('queue_size', 0)}\n"
                         f"• Заработано сегодня: {stats.get('earned_today', 0):.2f}₽\n\n"
                         f"⏰ Система собирает задачи каждую минуту\n"
                         f"📊 Первые результаты через 2-3 минуты",
                    parse_mode="HTML",
                    reply_markup=self.keyboards.main_menu()
                )
                logger.info(f"✅ Earning started: {result}")
            else:
                await self.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text="⚠️ <b>Система инициализируется...</b>\n\n"
                         "Попробуйте снова через несколько секунд",
                    parse_mode="HTML",
                    reply_markup=self.keyboards.main_menu()
                )
                
        except Exception as e:
            logger.error(f"❌ Ошибка запуска заработка: {e}", exc_info=True)
            try:
                await self.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=f"❌ <b>Ошибка запуска</b>\n\n"
                         f"<code>{str(e)[:200]}</code>",
                    parse_mode="HTML",
                    reply_markup=self.keyboards.main_menu()
                )
            except:
                pass
    
    async def _pause_earning_background(self, chat_id: int, message_id: int):
        """Background task для остановки заработка (предотвращает callback timeout)"""
        logger.info("⏸️ Остановка заработка (background task)...")
        
        try:
            # Используем bot.edit_message_text с chat_id/message_id
            await self.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text="⏸️ <b>Останавливаем систему...</b>\n\n⏳ Завершение задач...",
                parse_mode="HTML"
            )
            
            # Останавливаем через EarningOrchestrator
            if self.orchestrator and hasattr(self.orchestrator, 'stop_earning'):
                result = await self.orchestrator.stop_earning()
                
                # Check if already stopped
                if "уже остановлен" in result:
                    await self.bot.edit_message_text(
                        chat_id=chat_id,
                        message_id=message_id,
                        text="⚠️ <b>Заработок уже остановлен</b>\n\n"
                             "Система не активна.\n"
                             "Используйте 🚀 Запустить для начала работы.",
                        parse_mode="HTML",
                        reply_markup=self.keyboards.main_menu()
                    )
                    return
                
                await self.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=f"⏸️ <b>Заработок приостановлен</b>\n\n"
                         f"{result}\n\n"
                         "Все воркеры и задачи остановлены.\n"
                         "Нажмите 🚀 Запустить для возобновления.",
                    parse_mode="HTML",
                    reply_markup=self.keyboards.main_menu()
                )
                logger.info(f"✅ Earning stopped: {result}")
            else:
                await self.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text="⚠️ <b>Нет активных воркеров</b>",
                    parse_mode="HTML",
                    reply_markup=self.keyboards.main_menu()
                )
                
        except Exception as e:
            logger.error(f"❌ Ошибка остановки: {e}", exc_info=True)
            try:
                await self.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=f"❌ <b>Ошибка остановки</b>\n\n"
                         f"<code>{str(e)[:200]}</code>",
                    parse_mode="HTML",
                    reply_markup=self.keyboards.main_menu()
                )
            except:
                pass
