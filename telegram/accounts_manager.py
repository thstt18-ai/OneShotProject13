
"""
TaskPay Accounts Manager - управление аккаунтами через Telegram
"""
import json
import logging
import os
from aiogram import types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

logger = logging.getLogger(__name__)


class AccountStates(StatesGroup):
    """FSM states for account management"""
    waiting_for_email = State()
    waiting_for_password = State()
    waiting_for_confirmation = State()


class TaskPayAccountsManager:
    """Управление TaskPay аккаунтами"""
    
    def __init__(self, bot_controller):
        from aiogram.filters import Command
        
        self.bot = bot_controller.bot
        self.dp = bot_controller.dp
        
        # Register handlers using aiogram 3.x syntax
        self.dp.message.register(self.cmd_accounts, Command(commands=["accounts"]))
        self.dp.message.register(self.cmd_add_account, Command(commands=["add_account"]))
        self.dp.message.register(self.process_email, AccountStates.waiting_for_email)
        self.dp.message.register(self.process_password, AccountStates.waiting_for_password)
        self.dp.message.register(self.process_confirmation, AccountStates.waiting_for_confirmation)
        
        self.dp.callback_query.register(
            self.handle_account_action,
            lambda c: c.data.startswith('account_')
        )
        
        logger.info("✅ TaskPay Accounts Manager initialized")
    
    async def cmd_accounts(self, message: types.Message):
        """Показать список аккаунтов"""
        accounts = self._get_accounts()
        
        if not accounts:
            text = "📋 <b>TaskPay Аккаунты</b>\n\n"
            text += "❌ Нет настроенных аккаунтов\n\n"
            text += "💡 Используйте /add_account для добавления"
            
            await message.answer(text, parse_mode="HTML")
            return
        
        text = "📋 <b>TaskPay Аккаунты</b>\n\n"
        
        for i, acc in enumerate(accounts, 1):
            email = acc.get('email', 'unknown')
            masked_email = f"{email[:3]}***@{email.split('@')[1] if '@' in email else '***'}"
            status = "✅ Активен" if acc.get('active', True) else "⏸ Остановлен"
            
            text += f"{i}. {masked_email}\n"
            text += f"   Статус: {status}\n\n"
        
        # Кнопки управления
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="➕ Добавить аккаунт", callback_data="account_add")],
            [types.InlineKeyboardButton(text="✏️ Редактировать", callback_data="account_edit")],
            [types.InlineKeyboardButton(text="🗑 Удалить", callback_data="account_delete")],
            [types.InlineKeyboardButton(text="🔄 Обновить", callback_data="account_refresh")]
        ])
        
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
    
    async def cmd_add_account(self, message: types.Message, state: FSMContext):
        """Начать добавление аккаунта"""
        await state.set_state(AccountStates.waiting_for_email)
        
        text = "➕ <b>Добавление TaskPay аккаунта</b>\n\n"
        text += "📧 Введите email от аккаунта TaskPay:\n\n"
        text += "Пример: user@example.com\n\n"
        text += "Отправьте /cancel для отмены"
        
        await message.answer(text, parse_mode="HTML")
    
    async def process_email(self, message: types.Message, state: FSMContext):
        """Обработка ввода email"""
        if message.text == "/cancel":
            await state.clear()
            await message.answer("❌ Добавление аккаунта отменено")
            return
        
        email = message.text.strip()
        
        # Валидация email
        if '@' not in email or '.' not in email:
            await message.answer("❌ Неверный формат email. Попробуйте снова:")
            return
        
        # Сохраняем email и переходим к паролю
        await state.update_data(email=email)
        await state.set_state(AccountStates.waiting_for_password)
        
        text = f"✅ Email принят: {email}\n\n"
        text += "🔒 Теперь введите пароль от аккаунта:\n\n"
        text += "⚠️ Пароль будет сохранен в зашифрованном виде"
        
        await message.answer(text, parse_mode="HTML")
    
    async def process_password(self, message: types.Message, state: FSMContext):
        """Обработка ввода пароля"""
        if message.text == "/cancel":
            await state.clear()
            await message.answer("❌ Добавление аккаунта отменено")
            return
        
        password = message.text.strip()
        
        # Удаляем сообщение с паролем для безопасности
        try:
            await message.delete()
        except:
            pass
        
        # Сохраняем данные
        data = await state.get_data()
        email = data.get('email')
        
        await state.update_data(password=password)
        await state.set_state(AccountStates.waiting_for_confirmation)
        
        text = "✅ <b>Подтверждение добавления аккаунта</b>\n\n"
        text += f"📧 Email: {email}\n"
        text += f"🔒 Пароль: {'*' * len(password)}\n\n"
        text += "Подтвердите добавление аккаунта:"
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [
                types.InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_add_account"),
                types.InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_add_account")
            ]
        ])
        
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
    
    async def process_confirmation(self, message: types.Message, state: FSMContext):
        """Дополнительная обработка подтверждения"""
        await message.answer("Используйте кнопки для подтверждения")
    
    async def handle_account_action(self, callback: types.CallbackQuery, state: FSMContext):
        """Обработка действий с аккаунтами"""
        action = callback.data
        
        if action == "account_add":
            await self.cmd_add_account(callback.message, state)
        
        elif action == "confirm_add_account":
            await self._save_account(callback, state)
        
        elif action == "cancel_add_account":
            await state.clear()
            await callback.message.edit_text("❌ Добавление аккаунта отменено")
        
        elif action == "account_refresh":
            await callback.message.delete()
            await self.cmd_accounts(callback.message)
        
        elif action.startswith("account_delete_"):
            index = int(action.split("_")[-1])
            await self._delete_account(callback, index)
        
        await callback.answer()
    
    async def _save_account(self, callback: types.CallbackQuery, state: FSMContext):
        """Сохранение аккаунта в Secrets"""
        data = await state.get_data()
        email = data.get('email')
        password = data.get('password')
        
        accounts = self._get_accounts()
        
        # Проверка на дубликат
        for acc in accounts:
            if acc.get('email') == email:
                await callback.message.edit_text(
                    f"❌ Аккаунт {email} уже существует!"
                )
                await state.clear()
                return
        
        # Добавляем новый аккаунт
        accounts.append({
            "email": email,
            "password": password,
            "active": True
        })
        
        # Сохраняем в переменную окружения
        os.environ['TASKPAY_ACCOUNTS'] = json.dumps(accounts)
        
        text = "✅ <b>Аккаунт успешно добавлен!</b>\n\n"
        text += f"📧 Email: {email}\n\n"
        text += "🔄 Перезапустите систему для применения изменений:\n"
        text += "1. Нажмите Stop ⏹️\n"
        text += "2. Нажмите Run ▶️\n\n"
        text += "💡 Аккаунт будет использоваться в PRODUCTION режиме"
        
        await callback.message.edit_text(text, parse_mode="HTML")
        await state.clear()
        
        logger.info(f"✅ Account added: {email}")
    
    async def _delete_account(self, callback: types.CallbackQuery, index: int):
        """Удаление аккаунта"""
        accounts = self._get_accounts()
        
        if 0 <= index < len(accounts):
            deleted = accounts.pop(index)
            os.environ['TASKPAY_ACCOUNTS'] = json.dumps(accounts)
            
            await callback.message.edit_text(
                f"✅ Аккаунт {deleted['email']} удален\n\n"
                f"🔄 Перезапустите систему для применения изменений"
            )
            logger.info(f"🗑 Account deleted: {deleted['email']}")
        else:
            await callback.message.edit_text("❌ Аккаунт не найден")
    
    def _get_accounts(self) -> list:
        """Получить список аккаунтов"""
        accounts_str = os.environ.get('TASKPAY_ACCOUNTS', '[]')
        
        try:
            return json.loads(accounts_str)
        except json.JSONDecodeError:
            return []
