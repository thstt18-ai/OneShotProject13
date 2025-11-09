
"""
AI Graceful Degradation - Fallback стратегии при сбоях AI
Обеспечивает работу системы даже при недоступности AI API
"""
import logging
import re
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class AIGracefulDegradation:
    """Graceful degradation с fallback стратегиями"""
    
    def __init__(self):
        self.fallback_used_count = 0
        self.primary_success_count = 0
        
        # Паттерны для классификации задач
        self.task_patterns = {
            'social_subscription': [
                r'подпиш\w*', r'subscribe', r'телеграм', r'telegram',
                r'канал', r'channel', r'группа', r'group', r'instagram'
            ],
            'product_review': [
                r'отзыв', r'review', r'рецензи\w*', r'оцени\w*',
                r'rating', r'комментар\w*', r'comment'
            ],
            'social_engagement': [
                r'лайк', r'like', r'реакци\w*', r'репост', r'repost',
                r'share', r'поделись', r'класс'
            ],
            'content_creation': [
                r'напиш\w*', r'write', r'созда\w*', r'create',
                r'генер\w*', r'generate', r'текст', r'text'
            ],
            'registration': [
                r'регистр\w*', r'register', r'signup', r'sign up',
                r'зарег\w*', r'аккаунт', r'account'
            ],
            'survey': [
                r'опрос', r'survey', r'анкет\w*', r'questionnaire',
                r'голосов\w*', r'vote', r'poll'
            ]
        }
        
        logger.info("✅ Graceful Degradation initialized with pattern fallbacks")
    
    async def execute_with_fallback(
        self,
        primary_func,
        fallback_key: str,
        *args,
        **kwargs
    ):
        """Выполнить с fallback при ошибке"""
        
        try:
            # Пробуем основную функцию
            result = await primary_func(*args, **kwargs)
            self.primary_success_count += 1
            return result
            
        except Exception as e:
            logger.warning(f"⚠️ Primary AI failed for {fallback_key}: {e}")
            logger.info("🔄 Using fallback strategy")
            
            self.fallback_used_count += 1
            
            # Используем fallback
            if fallback_key == 'task_classification':
                return self._fallback_task_classification(*args, **kwargs)
            elif fallback_key == 'response_generation':
                return self._fallback_response_generation(*args, **kwargs)
            elif fallback_key == 'success_prediction':
                return self._fallback_success_prediction(*args, **kwargs)
            else:
                raise Exception(f"Unknown fallback key: {fallback_key}")
    
    def _fallback_task_classification(self, title: str, description: str) -> str:
        """Fallback классификация через паттерн-матчинг"""
        
        text = f"{title} {description}".lower()
        
        # Проверяем каждый тип задачи
        for task_type, patterns in self.task_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    logger.info(f"✅ Fallback classified as: {task_type}")
                    return task_type
        
        logger.info("⚠️ Fallback: unknown task type")
        return 'other'
    
    def _fallback_response_generation(
        self,
        task_type: str,
        context: Dict
    ) -> str:
        """Fallback генерация ответа по шаблонам"""
        
        templates = {
            'social_subscription': [
                "Подписался на канал, очень интересный контент!",
                "Отличный канал, рекомендую!",
                "Подписка оформлена, жду новых постов"
            ],
            'product_review': [
                "Товар отличный, доставка быстрая, рекомендую!",
                "Качество хорошее, соответствует описанию",
                "Всё супер, буду заказывать ещё"
            ],
            'social_engagement': [
                "👍",
                "Супер!",
                "Класс!"
            ],
            'other': [
                "Выполнено",
                "Готово",
                "Сделано"
            ]
        }
        
        import random
        responses = templates.get(task_type, templates['other'])
        response = random.choice(responses)
        
        logger.info(f"✅ Fallback response generated for {task_type}")
        return response
    
    def _fallback_success_prediction(self, task: Dict) -> Dict:
        """Fallback предсказание успешности"""
        
        # Простая эвристика на основе сложности
        complexity = task.get('complexity', 5)
        price = task.get('price', 0)
        
        # Базовая вероятность
        base_probability = 0.8
        
        # Корректировка по сложности
        complexity_factor = 1.0 - (complexity / 20)  # Чем проще, тем выше шанс
        
        # Корректировка по цене (низкая цена = проще задача)
        price_factor = 1.0 if price < 50 else 0.9
        
        probability = base_probability * complexity_factor * price_factor
        probability = max(0.5, min(0.95, probability))  # Ограничиваем 50-95%
        
        logger.info(f"✅ Fallback success prediction: {probability:.1%}")
        
        return {
            'probability': probability,
            'confidence': 0.6,  # Низкая уверенность для fallback
            'method': 'heuristic_fallback'
        }
    
    def get_stats(self) -> Dict:
        """Получить статистику использования fallback"""
        total = self.primary_success_count + self.fallback_used_count
        
        return {
            'fallback_used': self.fallback_used_count,
            'primary_success': self.primary_success_count,
            'total_calls': total,
            'fallback_rate': self.fallback_used_count / max(1, total)
        }
