
import logging
from typing import Dict, List
from datetime import datetime

logger = logging.getLogger(__name__)

class ChatController:
    """Контроллер для управления чатами с заказчиками через Telegram"""
    
    def __init__(self, reputation_agent=None):
        self.reputation_agent = reputation_agent
        self.active_chats = {}
        
        logger.info("✅ ChatController инициализирован")
    
    def get_chat_list(self) -> Dict:
        """Получить список чатов с заказчиками"""
        if not self.reputation_agent:
            return {
                'chats': [],
                'unread_count': 0,
                'ratings': {}
            }
        
        stats = self.reputation_agent.get_stats()
        
        return {
            'chats': self.reputation_agent.unread_messages,
            'unread_count': stats['unread_count'],
            'ratings': stats['ratings']
        }
    
    async def generate_ai_responses(self, message_id: str) -> List[str]:
        """
        Генерировать 3 варианта AI-ответа на сообщение
        
        Args:
            message_id: ID сообщения
        
        Returns:
            Список из 3 вариантов ответа
        """
        if not message_id or not isinstance(message_id, str):
            logger.warning("Invalid message_id provided")
            return [
                "Спасибо за сообщение! Обработаю в ближайшее время ✅",
                "Здравствуйте! Уже работаю над вашим вопросом 😊",
                "Привет! Понял вас, сейчас разберусь 👍"
            ]
        
        if not self.reputation_agent:
            logger.warning("ReputationAgent not initialized")
            return [
                "Спасибо за сообщение! Обработаю в ближайшее время ✅",
                "Здравствуйте! Уже работаю над вашим вопросом 😊",
                "Привет! Понял вас, сейчас разберусь 👍"
            ]
        
        # Найти сообщение
        message = None
        try:
            if not hasattr(self.reputation_agent, 'unread_messages'):
                logger.warning("ReputationAgent has no unread_messages")
                return [
                    "Спасибо за сообщение! Обработаю в ближайшее время ✅",
                    "Здравствуйте! Уже работаю над вашим вопросом 😊",
                    "Привет! Понял вас, сейчас разберусь 👍"
                ]
                
            if not isinstance(self.reputation_agent.unread_messages, list):
                logger.warning("unread_messages is not a list")
                return [
                    "Спасибо за сообщение! Обработаю в ближайшее время ✅",
                    "Здравствуйте! Уже работаю над вашим вопросом 😊",
                    "Привет! Понял вас, сейчас разберусь 👍"
                ]
                
            for msg in self.reputation_agent.unread_messages:
                if msg and isinstance(msg, dict) and msg.get('id') == message_id:
                    message = msg
                    break
        except Exception as e:
            logger.error(f"Error finding message: {e}", exc_info=True)
            return [
                "Спасибо за сообщение! Обработаю в ближайшее время ✅",
                "Здравствуйте! Уже работаю над вашим вопросом 😊",
                "Привет! Понял вас, сейчас разберусь 👍"
            ]
        
        if not message:
            logger.warning(f"⚠️ Сообщение {message_id} не найдено")
            return [
                "Спасибо за сообщение! Обработаю в ближайшее время ✅",
                "Здравствуйте! Уже работаю над вашим вопросом 😊",
                "Привет! Понял вас, сейчас разберусь 👍"
            ]
        
        # Validate message has required field
        if 'text' not in message or not message['text']:
            logger.warning(f"Message {message_id} has no valid 'text' field")
            return [
                "Спасибо за сообщение! Обработаю в ближайшее время ✅",
                "Здравствуйте! Уже работаю над вашим вопросом 😊",
                "Привет! Понял вас, сейчас разберусь 👍"
            ]
        
        context = {
            'platform': message.get('platform', 'Unknown'),
            'task_description': message.get('task_description', ''),
            'task_status': message.get('task_status', 'unknown')
        }
        
        try:
            responses = await self.reputation_agent.generate_response(message['text'], context)
            if not responses or not isinstance(responses, list) or len(responses) == 0:
                logger.warning("Generated responses are empty or invalid")
                return [
                    "Спасибо за сообщение! Обработаю в ближайшее время ✅",
                    "Здравствуйте! Уже работаю над вашим вопросом 😊",
                    "Привет! Понял вас, сейчас разберусь 👍"
                ]
            return responses
        except Exception as e:
            logger.error(f"Error generating responses: {e}", exc_info=True)
            return [
                "Спасибо за сообщение! Обработаю в ближайшее время ✅",
                "Здравствуйте! Уже работаю над вашим вопросом 😊",
                "Привет! Понял вас, сейчас разберусь 👍"
            ]
    
    async def send_chat_notification(self, chat_data: Dict, telegram_bot=None):
        """
        ЗАДАЧА 3: Отправить уведомление о новом чате в Telegram
        
        Args:
            chat_data: Данные чата
            telegram_bot: Экземпляр Telegram бота (aiogram.Bot)
        """
        if not telegram_bot:
            logger.debug("Telegram bot не передан, уведомление не отправлено")
            return
        
        try:
            import os
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
            
            admin_id = int(os.getenv('TELEGRAM_ADMIN_ID', 0))
            if admin_id == 0:
                logger.warning("⚠️ TELEGRAM_ADMIN_ID не настроен")
                return
            
            platform = chat_data.get('platform', 'Unknown')
            customer = chat_data.get('customer_id', 'Unknown')
            message_text = chat_data.get('text', '')
            chat_id = chat_data.get('id', 'unknown')
            
            # Генерация 3 вариантов ответа
            responses = await self.generate_ai_responses(chat_id)
            
            notification_text = f"💬 <b>Новое сообщение от заказчика</b>\n\n"
            notification_text += f"📱 <b>Платформа:</b> {platform}\n"
            notification_text += f"👤 <b>Заказчик:</b> {customer}\n\n"
            notification_text += f"📩 <b>Сообщение:</b>\n<i>{message_text[:200]}</i>\n\n"
            notification_text += f"🤖 <b>AI предлагает 3 варианта ответа:</b>\n\n"
            
            if responses:
                for i, response in enumerate(responses[:3], 1):
                    notification_text += f"{i}️⃣ {response[:100]}...\n\n"
            else:
                notification_text += "<i>Генерация ответов...</i>\n\n"
            
            notification_text += "Откройте раздел 💬 Чаты для ответа."
            
            # Кнопки быстрых действий
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💬 Открыть чаты", callback_data="agent_reputation_chats")],
                [InlineKeyboardButton(text="✅ Отметить прочитанным", callback_data=f"chat_mark_read_{chat_id}")]
            ])
            
            # Отправка через aiogram
            await telegram_bot.send_message(
                admin_id,
                notification_text,
                parse_mode="HTML",
                reply_markup=keyboard
            )
            
            logger.info(f"✅ Уведомление о чате отправлено в Telegram (платформа: {platform})")
            
        except Exception as e:
            logger.error(f"❌ Ошибка отправки уведомления о чате: {e}", exc_info=True)
    
    async def handle_dispute_appeal(self, platform: str, task_id: str, dispute_type: str, details: str) -> Dict:
        """
        Обработать апелляцию спора через ChatController
        
        Args:
            platform: Платформа
            task_id: ID задания
            dispute_type: Тип спора
            details: Детали
        
        Returns:
            Результат обработки
        """
        if not self.reputation_agent:
            return {'success': False, 'error': 'ReputationAgent not initialized'}
        
        return await self.reputation_agent.handle_dispute(platform, task_id, dispute_type, details)
    
    async def get_reputation_analytics(self) -> Dict:
        """
        Получить аналитику репутации
        
        Returns:
            Аналитика по всем платформам
        """
        if not self.reputation_agent:
            return {'error': 'ReputationAgent not initialized'}
        
        trends = await self.reputation_agent.analyze_reputation_trends()
        stats = self.reputation_agent.get_stats()
        
        return {
            'stats': stats,
            'trends': trends,
            'platforms': self.reputation_agent.ratings
        }
    
    async def send_response(self, message_id: str, response_text: str):
        """
        Отправить ответ на сообщение
        
        Args:
            message_id: ID сообщения
            response_text: Текст ответа
        """
        # В реальной реализации здесь отправка через Platform API
        logger.info(f"📤 Отправлен ответ на сообщение {message_id}: {response_text[:50]}...")
        
        if self.reputation_agent:
            # Найти сообщение и записать ответ
            for msg in self.reputation_agent.unread_messages:
                if msg.get('id') == message_id:
                    customer_id = msg.get('customer_id')
                    self.reputation_agent.record_message_sent(customer_id)
                    self.reputation_agent.unread_messages.remove(msg)
                    break
    
    def mark_chat_as_read(self, chat_id: str):
        """Отметить чат как прочитанный"""
        if self.reputation_agent:
            self.reputation_agent.unread_messages = [
                msg for msg in self.reputation_agent.unread_messages 
                if msg.get('id') != chat_id
            ]
            logger.info(f"✅ Чат {chat_id} отмечен как прочитанный")
    
    def get_chat_stats(self) -> Dict:
        """Получить статистику чатов"""
        if not self.reputation_agent:
            return {
                'total_messages': 0,
                'auto_replies': 0,
                'avg_response_time': 0
            }
        
        stats = self.reputation_agent.get_stats()
        
        return {
            'total_messages': stats['total_messages'],
            'auto_replies': stats['auto_replies'],
            'avg_response_time': stats['avg_response_time']
        }
