import logging
from aiogram import types
from datetime import datetime

logger = logging.getLogger(__name__)

class InlineHandler:
    """Обработчики inline кнопок"""
    
    def __init__(self, bot, queue):
        self.bot = bot
        self.queue = queue
    
    async def handle_balance(self, callback: types.CallbackQuery):
        """Обработка кнопки баланса"""
        await callback.answer("⏳ Загрузка...")
        
        try:
            balance = await self.queue.get("taskpay:balance:total") or "0"
            
            text = f"""
💰 **Текущий баланс:** {float(balance):.2f}₽
⏰ **Обновлено:** {datetime.now().strftime('%H:%M:%S')}
            """
            await callback.message.answer(text, parse_mode="Markdown")
        except Exception as e:
            logger.error(f"Balance error: {e}")
            await callback.message.answer("❌ Ошибка при получении баланса")
    
    async def handle_tasks(self, callback: types.CallbackQuery):
        """Обработка кнопки задач"""
        await callback.answer("⏳ Загрузка...")
        
        try:
            tasks_today = await self.queue.get("taskpay:tasks:today:count") or "0"
            earnings_today = await self.queue.get("taskpay:earnings:today") or "0"
            
            text = f"""
📋 **Статистика за сегодня:**
• Выполнено заданий: {tasks_today}
• Заработано: {float(earnings_today):.2f}₽
⏰ **Обновлено:** {datetime.now().strftime('%H:%M:%S')}
            """
            await callback.message.answer(text, parse_mode="Markdown")
        except Exception as e:
            logger.error(f"Tasks error: {e}")
            await callback.message.answer("❌ Ошибка при получении статистики")
    
    async def handle_check_ban(self, callback: types.CallbackQuery):
        """Обработка кнопки проверки бана"""
        await callback.answer("⏳ Проверка...", show_alert=False)
        
        try:
            from monitoring.ban_guardian import BanGuardian
            
            guardian = BanGuardian()
            is_banned = await guardian.check_all_accounts()
            
            if is_banned:
                await callback.message.answer(
                    "🚨 **ОБНАРУЖЕН БАН!**\n\nСистема автоматически остановлена.",
                    parse_mode="Markdown"
                )
            else:
                await callback.message.answer("✅ Все аккаунты в норме. Бан не обнаружен.")
        except Exception as e:
            logger.error(f"Ban check error: {e}")
            await callback.message.answer("❌ Ошибка проверки бана")
    
    async def handle_emergency_stop(self, callback: types.CallbackQuery):
        """Обработка кнопки аварийной остановки"""
        await callback.answer("🚨 Активация...", show_alert=True)
        
        try:
            from utils.emergency_stop import trigger_emergency_stop
            
            success = await trigger_emergency_stop()
            
            if success:
                await callback.message.answer("✅ Emergency stop активирован! Все воркеры остановлены.")
            else:
                await callback.message.answer("❌ Ошибка активации emergency stop")
        except Exception as e:
            logger.error(f"Emergency stop error: {e}")
            await callback.message.answer("❌ Ошибка активации emergency stop")
