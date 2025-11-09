
"""
Predictive Task Optimizer - Предиктивная оптимизация задач
Использует ML и статистику для предсказания лучших задач
"""
import asyncio
import logging
import time
from typing import Dict, List
from datetime import datetime, timedelta
from collections import defaultdict

logger = logging.getLogger(__name__)


class PredictiveTaskOptimizer:
    """Предиктивная оптимизация на основе ML и статистики"""
    
    def __init__(self, ai_analyzer):
        self.ai_analyzer = ai_analyzer
        self.execution_history = []
        self.success_patterns = defaultdict(list)
        self.failure_patterns = defaultdict(list)
        self.earnings_trends = []
        
        # Статистика по часам
        self.hourly_stats = {
            i: {
                'tasks': 0,
                'earnings': 0.0,
                'success_rate': 0.0,
                'avg_time': 0
            } for i in range(24)
        }
        
        # Статистика по типам задач
        self.type_stats = defaultdict(lambda: {
            'total': 0,
            'successful': 0,
            'failed': 0,
            'total_earnings': 0.0,
            'avg_earnings': 0.0,
            'success_rate': 0.0
        })
    
    async def predict_best_tasks(self, available_tasks: List[Dict]) -> List[Dict]:
        """Предсказание лучших задач для выполнения"""
        
        if not available_tasks:
            return []
        
        scored_tasks = []
        
        for task in available_tasks:
            try:
                # Получаем AI анализ
                analysis = await self.ai_analyzer.deep_analyze_task(
                    task.get('title', ''),
                    task.get('description', ''),
                    task.get('html', ''),
                    {'timestamp': time.time()}
                )
                
                # Рассчитываем предиктивный score
                predictive_score = await self._calculate_predictive_score(task, analysis)
                
                # Проверяем на success patterns
                pattern_match_score = self._check_success_patterns(task, analysis)
                
                # Финальный score
                final_score = (
                    predictive_score * 0.5 +
                    pattern_match_score * 0.3 +
                    analysis['success_prediction']['probability'] * 0.2
                )
                
                scored_tasks.append({
                    'task': task,
                    'score': final_score,
                    'analysis': analysis,
                    'predicted_earnings': analysis['success_prediction']['expected_earnings'],
                    'predicted_success_rate': analysis['success_prediction']['probability'],
                    'execution_priority': self._calculate_priority(final_score, analysis)
                })
                
            except Exception as e:
                logger.error(f"Error scoring task {task.get('id', 'unknown')}: {e}")
                continue
        
        # Сортируем по score
        scored_tasks.sort(key=lambda x: x['score'], reverse=True)
        
        logger.info(f"📊 Scored {len(scored_tasks)} tasks, top score: {scored_tasks[0]['score']:.3f}" if scored_tasks else "📊 No tasks scored")
        
        return scored_tasks[:15]  # Топ 15 задач
    
    async def _calculate_predictive_score(self, task: Dict, analysis: Dict) -> float:
        """Расчет предиктивного score"""
        
        # Базовый score из ожидаемого заработка
        base_score = analysis['success_prediction']['expected_earnings']
        
        # Корректируем на основе времени суток
        current_hour = datetime.now().hour
        hour_stats = self.hourly_stats[current_hour]
        hour_modifier = hour_stats['success_rate'] if hour_stats['success_rate'] > 0 else 0.7
        
        # Корректируем на основе типа задачи
        task_type = analysis['task_type']
        type_stats = self.type_stats[task_type]
        type_modifier = type_stats['success_rate'] if type_stats['success_rate'] > 0 else 0.75
        
        # Корректируем на основе сложности
        complexity = analysis['complexity']
        complexity_modifier = max(0.5, 1.0 - (complexity - 5) * 0.05)
        
        # Корректируем на основе risk
        risk_score = analysis['risk_assessment']['score']
        risk_modifier = 1.0 - risk_score * 0.3
        
        # Финальный score
        final_score = (
            base_score *
            hour_modifier *
            type_modifier *
            complexity_modifier *
            risk_modifier
        )
        
        return max(0.1, final_score)
    
    def _check_success_patterns(self, task: Dict, analysis: Dict) -> float:
        """Проверка на паттерны успеха"""
        
        task_type = analysis['task_type']
        
        if task_type not in self.success_patterns:
            return 0.5  # Нейтральный score для новых типов
        
        patterns = self.success_patterns[task_type]
        
        if not patterns:
            return 0.5
        
        # Анализируем похожие успешные задачи
        similarity_scores = []
        
        for pattern in patterns[-10:]:  # Последние 10 успешных
            similarity = self._calculate_task_similarity(task, pattern)
            similarity_scores.append(similarity)
        
        avg_similarity = sum(similarity_scores) / len(similarity_scores) if similarity_scores else 0.5
        
        return avg_similarity
    
    def _calculate_task_similarity(self, task1: Dict, task2: Dict) -> float:
        """Расчет похожести задач"""
        
        similarity = 0.0
        
        # Сравниваем заголовки
        title1 = task1.get('title', '').lower()
        title2 = task2.get('title', '').lower()
        
        common_words = set(title1.split()) & set(title2.split())
        if common_words:
            similarity += 0.3
        
        # Сравниваем цены
        price1 = task1.get('price', 0)
        price2 = task2.get('price', 0)
        
        if price1 > 0 and price2 > 0:
            price_diff = abs(price1 - price2) / max(price1, price2)
            if price_diff < 0.2:
                similarity += 0.2
        
        # Сравниваем категории
        if task1.get('category') == task2.get('category'):
            similarity += 0.3
        
        # Сравниваем сложность
        if abs(task1.get('difficulty', 5) - task2.get('difficulty', 5)) <= 1:
            similarity += 0.2
        
        return min(1.0, similarity)
    
    def _calculate_priority(self, score: float, analysis: Dict) -> str:
        """Расчет приоритета выполнения"""
        
        if score > 50 and analysis['success_prediction']['probability'] > 0.85:
            return 'critical'
        elif score > 30 and analysis['success_prediction']['probability'] > 0.7:
            return 'high'
        elif score > 15:
            return 'medium'
        else:
            return 'low'
    
    def update_statistics(self, execution_result: Dict):
        """Обновление статистики для улучшения предсказаний"""
        
        try:
            timestamp = execution_result.get('timestamp', time.time())
            hour = datetime.fromtimestamp(timestamp).hour
            task_type = execution_result.get('task_type', 'unknown')
            success = execution_result.get('success', False)
            earnings = execution_result.get('earnings', 0.0)
            
            # Обновляем hourly stats
            self.hourly_stats[hour]['tasks'] += 1
            self.hourly_stats[hour]['earnings'] += earnings
            
            # Пересчитываем success rate для часа
            hour_tasks = [
                t for t in self.execution_history[-100:]
                if datetime.fromtimestamp(t.get('timestamp', 0)).hour == hour
            ]
            if hour_tasks:
                success_count = sum(1 for t in hour_tasks if t.get('success', False))
                self.hourly_stats[hour]['success_rate'] = success_count / len(hour_tasks)
            
            # Обновляем type stats
            self.type_stats[task_type]['total'] += 1
            if success:
                self.type_stats[task_type]['successful'] += 1
                self.success_patterns[task_type].append(execution_result)
            else:
                self.type_stats[task_type]['failed'] += 1
                self.failure_patterns[task_type].append(execution_result)
            
            self.type_stats[task_type]['total_earnings'] += earnings
            
            # Пересчитываем средние
            total = self.type_stats[task_type]['total']
            if total > 0:
                self.type_stats[task_type]['avg_earnings'] = (
                    self.type_stats[task_type]['total_earnings'] / total
                )
                self.type_stats[task_type]['success_rate'] = (
                    self.type_stats[task_type]['successful'] / total
                )
            
            # Добавляем в историю
            self.execution_history.append(execution_result)
            
            # Ограничиваем размер истории
            if len(self.execution_history) > 1000:
                self.execution_history = self.execution_history[-1000:]
            
            # Ограничиваем success/failure patterns
            for patterns in [self.success_patterns, self.failure_patterns]:
                for task_type in patterns:
                    if len(patterns[task_type]) > 50:
                        patterns[task_type] = patterns[task_type][-50:]
            
        except Exception as e:
            logger.error(f"Error updating statistics: {e}")
    
    async def predict_daily_earnings(self, hours_ahead: int = 24) -> Dict:
        """Предсказание дневного заработка"""
        
        predictions = []
        current_time = datetime.now()
        
        for i in range(hours_ahead):
            hour = (current_time.hour + i) % 24
            hour_stats = self.hourly_stats[hour]
            
            # Базовое предсказание
            base_prediction = (
                hour_stats['earnings'] / max(hour_stats['tasks'], 1)
                if hour_stats['tasks'] > 0
                else 30.0  # Default
            )
            
            # Корректируем на основе успешности
            success_modifier = max(0.5, hour_stats['success_rate'])
            
            prediction = base_prediction * success_modifier
            
            predictions.append({
                'hour': hour,
                'predicted_earnings': round(prediction, 2),
                'confidence': round(success_modifier, 2),
                'tasks_expected': max(1, hour_stats['tasks'])
            })
        
        total_prediction = sum(p['predicted_earnings'] for p in predictions)
        avg_confidence = sum(p['confidence'] for p in predictions) / len(predictions)
        
        return {
            'hourly_breakdown': predictions,
            'total_predicted': round(total_prediction, 2),
            'average_confidence': round(avg_confidence, 2),
            'optimal_hours': self._identify_optimal_hours(predictions)
        }
    
    def _identify_optimal_hours(self, predictions: List[Dict]) -> List[int]:
        """Идентификация оптимальных часов для работы"""
        
        scored_hours = [
            (pred['hour'], pred['predicted_earnings'] * pred['confidence'])
            for pred in predictions
        ]
        
        scored_hours.sort(key=lambda x: x[1], reverse=True)
        
        return [hour for hour, score in scored_hours[:6]]
    
    def get_performance_summary(self) -> Dict:
        """Получение сводки производительности"""
        
        total_tasks = len(self.execution_history)
        
        if total_tasks == 0:
            return {
                'total_tasks': 0,
                'overall_success_rate': 0.0,
                'total_earnings': 0.0,
                'by_type': {}
            }
        
        successful_tasks = sum(1 for t in self.execution_history if t.get('success', False))
        total_earnings = sum(t.get('earnings', 0.0) for t in self.execution_history)
        
        return {
            'total_tasks': total_tasks,
            'overall_success_rate': round(successful_tasks / total_tasks, 3),
            'total_earnings': round(total_earnings, 2),
            'avg_earnings_per_task': round(total_earnings / total_tasks, 2),
            'by_type': dict(self.type_stats),
            'best_hour': max(self.hourly_stats.items(), key=lambda x: x[1]['earnings'])[0],
            'best_task_type': max(self.type_stats.items(), key=lambda x: x[1]['avg_earnings'])[0] if self.type_stats else None
        }
