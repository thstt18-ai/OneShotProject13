
"""
AI Task Analyzer - ИИ-анализатор задач TaskPay
Использует Gemini API для анализа и оптимизации выполнения задач
"""
import asyncio
import logging
import json
import re
import os
from typing import Dict, List, Optional
from datetime import datetime
import google.generativeai as genai

logger = logging.getLogger(__name__)


class TaskAIAnalyzer:
    """ИИ анализатор для TaskPay заданий"""
    
    def __init__(self):
        # Инициализация Gemini
        api_key = os.getenv('GEMINI_API_KEY')
        if api_key:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-pro')
            self.ai_enabled = True
            logger.info("✅ Gemini AI initialized")
        else:
            self.ai_enabled = False
            logger.warning("⚠️ GEMINI_API_KEY not found, using pattern matching")
        
        # Паттерны задач для fallback режима
        self.task_patterns = {
            'subscription': ['подпишись', 'подписка', 'telegram', 'канал', 'subscribe'],
            'review': ['отзыв', 'комментарий', 'напиши', 'отметь', 'review'],
            'like': ['лайк', 'поставь', 'сердечко', 'нравится', 'like'],
            'share': ['поделись', 'расскажи', 'репост', 'share'],
            'register': ['регистрация', 'зарегистрируйся', 'аккаунт', 'register'],
            'comment': ['комментарий', 'напиши', 'оставь', 'comment']
        }
    
    async def analyze_task(self, title: str, description: str, html: str = '') -> Dict:
        """Полный анализ задачи через ИИ"""
        
        if self.ai_enabled:
            try:
                return await self._ai_based_analysis(title, description, html)
            except Exception as e:
                logger.error(f"AI analysis failed: {e}, falling back to patterns")
        
        # Fallback на паттерн-матчинг
        return self._pattern_based_analysis(title, description)
    
    async def _ai_based_analysis(self, title: str, description: str, html: str) -> Dict:
        """Анализ через Gemini AI"""
        
        prompt = f"""
        Проанализируй задание TaskPay и определи:
        
        НАЗВАНИЕ: {title}
        ОПИСАНИЕ: {description}
        HTML: {html[:500] if html else 'отсутствует'}
        
        НУЖНО ОПРЕДЕЛИТЬ:
        1. Тип задания (subscription, review, like, share, register, comment, other)
        2. Требуемые действия (список конкретных шагов)
        3. Сложность (1-10)
        4. Оптимальное время выполнения (в секундах)
        5. URL для выполнения (если есть)
        6. Ключевые параметры
        
        ОТВЕТ СТРОГО В JSON ФОРМАТЕ:
        {{
            "type": "тип_задания",
            "actions": ["действие1", "действие2"],
            "difficulty": 5,
            "estimated_time": 120,
            "target_url": "url или пусто",
            "parameters": {{"key": "value"}}
        }}
        """
        
        response = await asyncio.to_thread(
            self.model.generate_content,
            prompt
        )
        
        try:
            # Извлекаем JSON из ответа
            response_text = response.text
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                return self._validate_ai_analysis(result)
        except Exception as e:
            logger.error(f"Failed to parse AI response: {e}")
        
        # Если парсинг не удался, используем паттерны
        return self._pattern_based_analysis(title, description)
    
    def _pattern_based_analysis(self, title: str, description: str) -> Dict:
        """Анализ на основе паттернов (fallback)"""
        text = f"{title} {description}".lower()
        
        # Определяем тип по ключевым словам
        task_type = 'other'
        max_matches = 0
        
        for type_key, keywords in self.task_patterns.items():
            matches = sum(1 for keyword in keywords if keyword in text)
            if matches > max_matches:
                max_matches = matches
                task_type = type_key
        
        # Определяем действия
        actions = self._get_actions_for_type(task_type)
        
        # Извлекаем URL если есть
        target_url = self._extract_url(text)
        
        return {
            'type': task_type,
            'actions': actions,
            'difficulty': self._estimate_difficulty(task_type),
            'estimated_time': self._estimate_time(task_type),
            'target_url': target_url,
            'parameters': {}
        }
    
    def _get_actions_for_type(self, task_type: str) -> List[str]:
        """Получить действия для типа задачи"""
        actions_map = {
            'subscription': ['open_channel', 'click_subscribe', 'verify_subscription'],
            'review': ['open_product', 'write_review', 'submit_review'],
            'like': ['open_content', 'click_like', 'verify_like'],
            'share': ['open_content', 'click_share', 'select_platform'],
            'register': ['open_site', 'fill_form', 'submit_registration'],
            'comment': ['open_content', 'write_comment', 'submit_comment']
        }
        return actions_map.get(task_type, ['analyze', 'execute', 'verify'])
    
    def _estimate_difficulty(self, task_type: str) -> int:
        """Оценить сложность задачи"""
        difficulty_map = {
            'subscription': 2,
            'like': 1,
            'share': 3,
            'comment': 4,
            'review': 5,
            'register': 6
        }
        return difficulty_map.get(task_type, 5)
    
    def _estimate_time(self, task_type: str) -> int:
        """Оценить время выполнения в секундах"""
        time_map = {
            'subscription': 60,
            'like': 30,
            'share': 90,
            'comment': 120,
            'review': 180,
            'register': 240
        }
        return time_map.get(task_type, 120)
    
    def _extract_url(self, text: str) -> str:
        """Извлечь URL из текста"""
        # Паттерны для различных URL
        patterns = [
            r'https?://[^\s]+',
            r't\.me/[a-zA-Z0-9_]+',
            r'vk\.com/[a-zA-Z0-9_]+',
            r'instagram\.com/[a-zA-Z0-9_]+'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group()
        
        return ''
    
    def _validate_ai_analysis(self, analysis: Dict) -> Dict:
        """Валидация результата ИИ анализа"""
        required_fields = {
            'type': 'other',
            'actions': [],
            'difficulty': 5,
            'estimated_time': 120,
            'target_url': '',
            'parameters': {}
        }
        
        for field, default in required_fields.items():
            if field not in analysis:
                analysis[field] = default
        
        return analysis
    
    async def generate_review_text(self, product_name: str = 'продукт', category: str = 'general') -> str:
        """Генерация отзыва через ИИ"""
        
        if not self.ai_enabled:
            # Простые шаблоны для fallback
            templates = [
                f"Отличный {product_name}! Очень доволен покупкой, рекомендую.",
                f"Качественный товар, быстрая доставка. {product_name.capitalize()} соответствует описанию.",
                f"Пользуюсь уже неделю, все отлично! {product_name.capitalize()} работает как надо."
            ]
            import random
            return random.choice(templates)
        
        try:
            prompt = f"""
            Напиши положительный отзыв о товаре "{product_name}" (категория: {category}).
            
            Требования:
            - Длина 2-3 предложения
            - Уникальный текст
            - Человеческий стиль
            - Правдоподобно
            - На русском языке
            
            Только текст отзыва, без пояснений:
            """
            
            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt
            )
            
            return response.text.strip()
            
        except Exception as e:
            logger.error(f"Review generation failed: {e}")
            return f"Отличный {product_name}! Очень доволен покупкой, рекомендую."
    
    async def generate_comment(self, content_topic: str = 'пост') -> str:
        """Генерация комментария через ИИ"""
        
        if not self.ai_enabled:
            templates = [
                "Интересно! Спасибо за информацию.",
                "Согласен полностью, отличный материал!",
                "Очень познавательно, буду следить за обновлениями."
            ]
            import random
            return random.choice(templates)
        
        try:
            prompt = f"""
            Напиши короткий положительный комментарий к посту на тему "{content_topic}".
            
            Требования:
            - 1-2 предложения
            - Естественный стиль
            - Уникальный текст
            - На русском языке
            
            Только текст комментария:
            """
            
            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt
            )
            
            return response.text.strip()
            
        except Exception as e:
            logger.error(f"Comment generation failed: {e}")
            return "Интересно! Спасибо за информацию."
    
    async def optimize_task_execution(self, task_data: Dict, previous_results: List[Dict]) -> Dict:
        """Оптимизация выполнения на основе предыдущих результатов"""
        
        if not self.ai_enabled or not previous_results:
            return {}
        
        try:
            # Берем последние 5 результатов
            recent_results = previous_results[-5:]
            
            prompt = f"""
            Проанализируй результаты выполнения задач и предложи оптимизацию:
            
            ТЕКУЩАЯ ЗАДАЧА: {task_data}
            
            ПОСЛЕДНИЕ РЕЗУЛЬТАТЫ: {json.dumps(recent_results, ensure_ascii=False)}
            
            Найди:
            - Оптимальное время для выполнения
            - Потенциальные проблемы
            - Рекомендации для улучшения success rate
            
            ОТВЕТ В JSON:
            {{
                "recommended_delay": 120,
                "risk_level": "low/medium/high",
                "suggestions": ["совет1", "совет2"]
            }}
            """
            
            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt
            )
            
            json_match = re.search(r'\{.*\}', response.text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            
        except Exception as e:
            logger.error(f"Optimization failed: {e}")
        
        return {}
