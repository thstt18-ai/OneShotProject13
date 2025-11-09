"""
Advanced Task AI Analyzer - Продвинутый ИИ-анализатор задач
Использует Gemini AI для глубокого анализа и классификации задач
С circuit breaker и graceful degradation для надежности
"""
import asyncio
import logging
import json
import re
import os
from typing import Dict, List, Optional
from datetime import datetime
import google.generativeai as genai
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)


class AdvancedTaskAIAnalyzer:
    """Продвинутый ИИ анализатор с ML моделями"""

    def __init__(self):
        self.gemini_api_key = os.getenv('GEMINI_API_KEY', '')
        self.model = None

        # Загружаем production конфигурацию
        from config.production_config import ProductionConfig
        
        # CRITICAL FIX: Добавляем circuit breaker и graceful degradation
        from ai.circuit_breaker import AICircuitBreaker
        from ai.graceful_degradation import AIGracefulDegradation

        self.circuit_breaker = AICircuitBreaker(
            failure_threshold=ProductionConfig.CIRCUIT_BREAKER_THRESHOLD,
            timeout=ProductionConfig.CIRCUIT_BREAKER_TIMEOUT,
            success_threshold=ProductionConfig.CIRCUIT_BREAKER_SUCCESS_THRESHOLD
        )
        self.graceful_degradation = AIGracefulDegradation()

        # Инициализация Gemini с production параметрами
        if self.gemini_api_key:
            try:
                genai.configure(api_key=self.gemini_api_key)
                generation_config = {
                    "temperature": ProductionConfig.GEMINI_TEMPERATURE,
                    "top_p": ProductionConfig.GEMINI_TOP_P,
                    "top_k": ProductionConfig.GEMINI_TOP_K,
                    "max_output_tokens": ProductionConfig.GEMINI_MAX_OUTPUT_TOKENS,
                }
                self.model = genai.GenerativeModel(
                    ProductionConfig.GEMINI_MODEL,
                    generation_config=generation_config
                )
                logger.info(f"✅ Gemini AI initialized for production: {ProductionConfig.GEMINI_MODEL}")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Gemini: {e}")
                self.model = None
        else:
            logger.warning("⚠️ GEMINI_API_KEY not set, using fallback methods")

        # База знаний по задачам с расширенными метриками
        self.task_knowledge_base = {
            'social_subscription': {
                'patterns': ['подпишись', 'подписка', 'telegram', 'канал', 'follow', 'subscribe', 'тг'],
                'success_rate': 0.95,
                'avg_earnings': 25,
                'execution_time': 60,
                'complexity': 2,
                'risk_level': 'low',
                'ai_confidence': 0.98
            },
            'product_review': {
                'patterns': ['отзыв', 'комментарий', 'напиши', 'рецензия', 'review', 'оцени'],
                'success_rate': 0.88,
                'avg_earnings': 50,
                'execution_time': 180,
                'complexity': 5,
                'risk_level': 'medium',
                'ai_confidence': 0.92
            },
            'social_engagement': {
                'patterns': ['лайк', 'нравится', 'сердечко', 'like', 'reaction', 'поставь'],
                'success_rate': 0.92,
                'avg_earnings': 15,
                'execution_time': 30,
                'complexity': 1,
                'risk_level': 'low',
                'ai_confidence': 0.99
            },
            'content_creation': {
                'patterns': ['напиши', 'создай', 'опиши', 'пост', 'content', 'текст'],
                'success_rate': 0.75,
                'avg_earnings': 75,
                'execution_time': 300,
                'complexity': 7,
                'risk_level': 'high',
                'ai_confidence': 0.85
            },
            'registration': {
                'patterns': ['регистрация', 'зарегистрируйся', 'аккаунт', 'sign up', 'создай аккаунт'],
                'success_rate': 0.65,
                'avg_earnings': 100,
                'execution_time': 240,
                'complexity': 6,
                'risk_level': 'medium',
                'ai_confidence': 0.87
            },
            'comment': {
                'patterns': ['комментарий', 'оставь', 'comment', 'ответь', 'напиши мнение'],
                'success_rate': 0.80,
                'avg_earnings': 35,
                'execution_time': 120,
                'complexity': 4,
                'risk_level': 'low',
                'ai_confidence': 0.94
            },
            'share': {
                'patterns': ['поделись', 'расскажи', 'репост', 'share', 'распространи'],
                'success_rate': 0.85,
                'avg_earnings': 20,
                'execution_time': 90,
                'complexity': 3,
                'risk_level': 'low',
                'ai_confidence': 0.96
            }
        }

        # ML модели (загрузятся если доступны)
        self.task_classifier = self._load_ml_model('task_classifier')
        self.success_predictor = self._load_ml_model('success_predictor')

        # История для обучения
        self.analysis_history = []

        # Статистика
        self.total_analyses = 0
        self.successful_analyses = 0
        self.failed_analyses = 0

    def _load_ml_model(self, model_name: str):
        """Загрузка ML модели если доступна"""
        model_path = Path(f'ml/models/{model_name}.pkl')
        if model_path.exists():
            try:
                with open(model_path, 'rb') as f:
                    model = pickle.load(f)
                logger.info(f"✅ Loaded ML model: {model_name}")
                return model
            except Exception as e:
                logger.warning(f"⚠️ Failed to load ML model {model_name}: {e}")
                return None
        return None

    async def analyze_task(self, title: str, description: str, html: str = '') -> Dict:
        """Метод-обертка для обратной совместимости со SmartTaskExecutor"""
        return await self.deep_analyze_task(title, description, html)
    
    async def deep_analyze_task(self, title: str, description: str, html: str = '', metadata: Dict = None) -> Dict:
        """Глубокий анализ задачи с многомодельным подходом"""

        metadata = metadata or {}

        # 1. Классификация типа задачи
        task_type = await self._classify_task_type(title, description, html)

        # 2. Извлечение параметров
        parameters = await self._extract_task_parameters(title, description, html)

        # 3. Оценка сложности
        complexity = self._predict_complexity(task_type, title, description, parameters)

        # 4. Прогноз успешности
        success_prediction = await self._predict_success_rate(task_type, complexity, parameters, metadata)

        # 5. Генерация стратегии выполнения
        execution_strategy = await self._generate_execution_strategy(task_type, parameters, complexity)

        # 6. Расчет оптимального времени
        optimal_timing = self._calculate_optimal_timing(task_type, complexity)

        # 7. Расчет confidence score
        confidence_score = self._calculate_confidence_score(task_type, success_prediction)

        analysis = {
            'task_type': task_type,
            'parameters': parameters,
            'complexity': complexity,
            'success_prediction': success_prediction,
            'execution_strategy': execution_strategy,
            'optimal_timing': optimal_timing,
            'confidence_score': confidence_score,
            'risk_assessment': self._assess_risk(task_type, complexity, parameters),
            'timestamp': datetime.now().isoformat()
        }

        # Сохраняем в историю
        self.analysis_history.append(analysis)

        return analysis

    async def _classify_task_type(self, title: str, description: str, html: str) -> str:
        """Классификация типа задачи с помощью ИИ"""

        text = f"{title} {description}".lower()

        # Сначала пробуем pattern matching
        task_type = 'other'
        max_matches = 0

        for type_key, type_info in self.task_knowledge_base.items():
            matches = sum(1 for keyword in type_info['patterns'] if keyword in text)
            if matches > max_matches:
                max_matches = matches
                task_type = type_key

        # Если найдено совпадение и confidence высокий, возвращаем
        if max_matches >= 2:
            return task_type

        # Используем Gemini для сложных случаев
        if self.model is not None and max_matches < 2:
            try:
                prompt = f"""
                Классифицируй тип задания TaskPay ОДНИМ СЛОВОМ:

                НАЗВАНИЕ: {title}
                ОПИСАНИЕ: {description}

                Возможные типы:
                social_subscription, product_review, social_engagement, content_creation, registration, comment, share, other

                Ответ ТОЛЬКО тип (одно слово):
                """

                response = await asyncio.to_thread(
                    self.model.generate_content,
                    prompt
                )

                ai_type = response.text.strip().lower()
                if ai_type in self.task_knowledge_base:
                    logger.info(f"🤖 AI classified task as: {ai_type}")
                    return ai_type

            except Exception as e:
                logger.error(f"AI classification failed: {e}")

        return task_type

    async def _extract_task_parameters(self, title: str, description: str, html: str) -> Dict:
        """Извлечение параметров задачи"""

        parameters = {}

        # Извлекаем URL
        text = f"{title} {description} {html}"
        url_patterns = [
            r'https?://[^\s]+',
            r't\.me/[a-zA-Z0-9_]+',
            r'vk\.com/[a-zA-Z0-9_]+',
            r'instagram\.com/[a-zA-Z0-9_]+'
        ]

        for pattern in url_patterns:
            match = re.search(pattern, text)
            if match:
                parameters['target_url'] = match.group()
                break

        # Извлекаем требования
        if 'подпи' in text.lower():
            parameters['action'] = 'subscribe'
        elif 'отзыв' in text.lower() or 'review' in text.lower():
            parameters['action'] = 'review'
        elif 'лайк' in text.lower() or 'like' in text.lower():
            parameters['action'] = 'like'
        elif 'коммент' in text.lower() or 'comment' in text.lower():
            parameters['action'] = 'comment'

        # Извлекаем платформу
        if 'telegram' in text.lower() or 't.me' in text.lower():
            parameters['platform'] = 'telegram'
        elif 'vk' in text.lower() or 'вконтакте' in text.lower():
            parameters['platform'] = 'vk'
        elif 'instagram' in text.lower() or 'insta' in text.lower():
            parameters['platform'] = 'instagram'

        return parameters

    def _predict_complexity(self, task_type: str, title: str, description: str, parameters: Dict) -> int:
        """Оценка сложности задачи (1-10)"""

        # Базовая сложность из knowledge base
        base_complexity = self.task_knowledge_base.get(task_type, {}).get('complexity', 5)

        # Корректируем на основе параметров
        complexity = base_complexity

        # Усложняющие факторы
        if len(description) > 200:
            complexity += 1
        if 'target_url' not in parameters:
            complexity += 1
        if 'подробно' in description.lower() or 'детально' in description.lower():
            complexity += 1
        if parameters.get('action') == 'review':
            complexity += 1

        return min(10, max(1, complexity))

    async def _predict_success_rate(self, task_type: str, complexity: int, parameters: Dict, metadata: Dict) -> Dict:
        """Прогноз успешности выполнения"""

        # Базовая вероятность из knowledge base
        base_rate = self.task_knowledge_base.get(task_type, {}).get('success_rate', 0.5)

        # Корректируем на основе сложности
        complexity_modifier = 1.0 - (complexity - 5) * 0.05

        # Корректируем на основе параметров
        param_modifier = 1.0
        if 'target_url' in parameters:
            param_modifier += 0.05
        if parameters.get('platform') in ['telegram', 'vk']:
            param_modifier += 0.03

        # Финальная вероятность
        probability = min(0.99, max(0.1, base_rate * complexity_modifier * param_modifier))

        # Ожидаемый заработок
        base_earnings = self.task_knowledge_base.get(task_type, {}).get('avg_earnings', 30)
        expected_earnings = base_earnings * probability

        return {
            'probability': round(probability, 3),
            'expected_earnings': round(expected_earnings, 2),
            'confidence': round(self.task_knowledge_base.get(task_type, {}).get('ai_confidence', 0.8), 3),
            'factors': {
                'base_rate': base_rate,
                'complexity_modifier': complexity_modifier,
                'param_modifier': param_modifier
            }
        }

    async def _generate_execution_strategy(self, task_type: str, parameters: Dict, complexity: int) -> Dict:
        """Генерация стратегии выполнения"""

        strategy = {
            'approach': 'standard',
            'steps': [],
            'timing': {},
            'validation': []
        }

        # Определяем подход на основе типа
        if task_type == 'social_subscription':
            strategy['approach'] = 'direct'
            strategy['steps'] = ['open_link', 'verify_page', 'click_subscribe', 'confirm_subscription']
            strategy['timing'] = {'min_delay': 2, 'max_delay': 5, 'total_time': 60}
            strategy['validation'] = ['check_subscription_status']

        elif task_type == 'product_review':
            strategy['approach'] = 'ai_generated'
            strategy['steps'] = ['open_product', 'analyze_product', 'generate_review', 'submit_review']
            strategy['timing'] = {'min_delay': 30, 'max_delay': 60, 'total_time': 180}
            strategy['validation'] = ['check_review_posted', 'verify_uniqueness']

        elif task_type == 'social_engagement':
            strategy['approach'] = 'quick'
            strategy['steps'] = ['open_content', 'click_like', 'verify_like']
            strategy['timing'] = {'min_delay': 1, 'max_delay': 3, 'total_time': 30}
            strategy['validation'] = ['check_like_registered']

        elif task_type == 'comment':
            strategy['approach'] = 'ai_generated'
            strategy['steps'] = ['read_content', 'generate_comment', 'post_comment', 'verify_post']
            strategy['timing'] = {'min_delay': 15, 'max_delay': 30, 'total_time': 120}
            strategy['validation'] = ['check_comment_visible', 'verify_uniqueness']

        else:
            strategy['approach'] = 'adaptive'
            strategy['steps'] = ['analyze_requirements', 'execute_task', 'verify_completion']
            strategy['timing'] = {'min_delay': 10, 'max_delay': 20, 'total_time': complexity * 30}
            strategy['validation'] = ['check_task_completed']

        return strategy

    def _calculate_optimal_timing(self, task_type: str, complexity: int) -> Dict:
        """Расчет оптимального времени выполнения"""

        base_time = self.task_knowledge_base.get(task_type, {}).get('execution_time', 120)

        # Корректируем на основе сложности
        time_modifier = 1.0 + (complexity - 5) * 0.1
        optimal_time = int(base_time * time_modifier)

        return {
            'estimated_seconds': optimal_time,
            'min_seconds': int(optimal_time * 0.8),
            'max_seconds': int(optimal_time * 1.2),
            'recommended_start_delay': int(optimal_time * 0.1)
        }

    def _calculate_confidence_score(self, task_type: str, success_prediction: Dict) -> float:
        """Расчет общего confidence score"""

        ai_confidence = self.task_knowledge_base.get(task_type, {}).get('ai_confidence', 0.5)
        prediction_confidence = success_prediction['confidence']

        # Комбинируем confidence scores
        combined = (ai_confidence * 0.6 + prediction_confidence * 0.4)

        return round(combined, 3)

    def _assess_risk(self, task_type: str, complexity: int, parameters: Dict) -> Dict:
        """Оценка рисков выполнения"""

        base_risk = self.task_knowledge_base.get(task_type, {}).get('risk_level', 'medium')

        risk_score = {
            'low': 0.2,
            'medium': 0.5,
            'high': 0.8
        }.get(base_risk, 0.5)

        # Увеличиваем риск на основе сложности
        if complexity > 7:
            risk_score += 0.1

        # Снижаем риск если есть четкие параметры
        if 'target_url' in parameters and 'platform' in parameters:
            risk_score -= 0.05

        risk_score = min(0.95, max(0.05, risk_score))

        if risk_score < 0.3:
            risk_level = 'low'
        elif risk_score < 0.6:
            risk_level = 'medium'
        else:
            risk_level = 'high'

        return {
            'level': risk_level,
            'score': round(risk_score, 3),
            'factors': {
                'base_risk': base_risk,
                'complexity_impact': complexity > 7,
                'parameter_completeness': bool('target_url' in parameters)
            }
        }

    async def generate_dynamic_response(self, task_type: str, context: Dict, previous_responses: List[str] = None) -> str:
        """Генерация динамического ответа с учетом предыдущих"""

        previous_responses = previous_responses or []

        # Если AI не доступен, используем templates
        if self.model is None:
            from ai.task_analyzer import TaskAIAnalyzer
            fallback_analyzer = TaskAIAnalyzer()

            if task_type == 'product_review':
                return await fallback_analyzer.generate_review_text(
                    context.get('product_name', 'продукт'),
                    context.get('category', 'general')
                )
            elif task_type == 'comment':
                return await fallback_analyzer.generate_comment(
                    context.get('topic', 'пост')
                )
            else:
                return "Отлично! Спасибо за возможность."

        # Используем AI для генерации
        try:
            uniqueness_context = ""
            if previous_responses:
                uniqueness_context = f"\n\nИЗБЕГАЙ повторения этих фраз:\n{', '.join(previous_responses[-3:])}"

            prompt = f"""
            Сгенерируй уникальный {'отзыв' if task_type == 'product_review' else 'комментарий'} для:
            Контекст: {context}

            Требования:
            - 2-3 предложения
            - Естественный человеческий стиль
            - Положительный тон
            - Уникальность
            - На русском языке
            {uniqueness_context}

            Только текст {'отзыва' if task_type == 'product_review' else 'комментария'}:
            """

            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt
            )

            return response.text.strip()

        except Exception as e:
            logger.error(f"Dynamic response generation failed: {e}")
            return "Отличный продукт! Очень доволен."

    def get_statistics(self) -> Dict:
        """Получение статистики анализа"""

        total = len(self.analysis_history)
        if total == 0:
            return {'total_analyzed': 0}

        by_type = {}
        for analysis in self.analysis_history:
            task_type = analysis['task_type']
            by_type[task_type] = by_type.get(task_type, 0) + 1

        avg_confidence = sum(a['confidence_score'] for a in self.analysis_history) / total

        return {
            'total_analyzed': total,
            'by_type': by_type,
            'average_confidence': round(avg_confidence, 3),
            'ai_enabled': self.model is not None
        }