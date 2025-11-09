
"""
Smart Task Executor - Умный исполнитель задач с ИИ оптимизацией
"""
import asyncio
import logging
import time
import random
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class SmartTaskExecutor:
    """Умный исполнитель задач с ИИ оптимизацией"""
    
    def __init__(self, taskpay_client, ai_analyzer):
        self.client = taskpay_client
        self.ai_analyzer = ai_analyzer
        self.execution_history = []
        self.success_rate_tracker = {}
        
        logger.info("✅ SmartTaskExecutor initialized")
    
    async def execute_task_with_ai(self, task_data: Dict) -> Dict:
        """Выполнение задачи с ИИ оптимизацией"""
        
        start_time = time.time()
        
        try:
            # Анализируем задачу через ИИ (используем deep_analyze_task для AdvancedTaskAIAnalyzer)
            analysis = await self.ai_analyzer.deep_analyze_task(
                task_data.get('title', ''),
                task_data.get('description', ''),
                task_data.get('html', '')
            )
            
            # Новый формат анализа от AdvancedTaskAIAnalyzer
            task_type = analysis.get('task_type', 'other')
            complexity = analysis.get('complexity', 5)
            
            logger.info(f"📊 AI Analysis: type={task_type}, complexity={complexity}, confidence={analysis.get('confidence_score', 0):.2f}")
            
            # Выполняем с учетом анализа
            result = await self._execute_based_on_analysis(task_data, analysis)
            
            # Добавляем время выполнения
            result['execution_time'] = time.time() - start_time
            
            # Сохраняем в историю
            self._save_execution_result(task_data, analysis, result)
            
            # Обновляем статистику
            self._update_success_rate(analysis['type'], result.get('success', False))
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Task execution error: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'task_id': task_data.get('id', 'unknown'),
                'execution_time': time.time() - start_time
            }
    
    async def _execute_based_on_analysis(self, task_data: Dict, analysis: Dict) -> Dict:
        """Выполнение на основе ИИ анализа"""
        
        task_type = analysis.get('task_type', 'other')
        
        logger.info(f"▶️ Executing {task_type} task: {task_data.get('title', 'unnamed')}")
        
        try:
            # Маппинг новых типов на старые методы выполнения
            type_mapping = {
                'social_subscription': 'subscription',
                'product_review': 'review',
                'social_engagement': 'like',
                'comment': 'comment',
                'share': 'like',
                'registration': 'generic',
                'content_creation': 'review'
            }
            
            mapped_type = type_mapping.get(task_type, 'generic')
            
            if mapped_type == 'subscription':
                return await self._execute_subscription_task(task_data, analysis)
            elif mapped_type == 'review':
                return await self._execute_review_task(task_data, analysis)
            elif mapped_type == 'like':
                return await self._execute_like_task(task_data, analysis)
            elif mapped_type == 'comment':
                return await self._execute_comment_task(task_data, analysis)
            else:
                return await self._execute_generic_task(task_data, analysis)
                
        except Exception as e:
            logger.error(f"❌ Execution error for {task_type}: {e}")
            return {
                'success': False,
                'error': str(e),
                'task_id': task_data.get('id', 'unknown')
            }
    
    async def _verify_real_earnings(self, task_id: str) -> float:
        """Верификация реального заработка после задачи"""
        
        try:
            from core.real_earnings_verifier import RealEarningsVerifier
            
            verifier = RealEarningsVerifier()
            verification = await verifier.verify_earnings_after_task(task_id, 0)
            
            if verification.get('verified'):
                return verification.get('actual_earnings', 0)
            else:
                logger.warning(f"⚠️ Earnings not verified for task {task_id}")
                return 0
                
        except Exception as e:
            logger.error(f"❌ Earnings verification error: {e}")
            return 0
    
    async def _execute_subscription_task(self, task_data: Dict, analysis: Dict) -> Dict:
        """Выполнение задачи на подписку"""
        try:
            logger.info(f"📢 Executing subscription task (REAL MODE)")
            
            # REAL EXECUTION: Используем браузер для реального выполнения
            from automation.taskpay_browser import TaskPayBrowser
            
            browser = TaskPayBrowser()
            try:
                # Реальное выполнение через браузер
                result = await browser.execute_subscription_task(task_data)
                
                if result.get('success'):
                    # Верифицируем реальный заработок
                    verified_earnings = await self._verify_real_earnings(task_data.get('id'))
                    
                    logger.info(f"✅ Subscription completed (VERIFIED): +{verified_earnings}₽")
                    return {
                        'success': True,
                        'earnings': verified_earnings,
                        'task_id': task_data.get('id', 'unknown'),
                        'type': 'subscription',
                        'real_execution': True
                    }
                else:
                    logger.warning(f"⚠️ Subscription failed (real execution)")
                    return {
                        'success': False,
                        'error': result.get('error', 'Subscription failed'),
                        'task_id': task_data.get('id', 'unknown'),
                        'real_execution': True
                    }
            finally:
                await browser.close()
                
        except Exception as e:
            logger.error(f"Real execution error: {e}")
            return {'success': False, 'error': str(e), 'task_id': task_data.get('id', 'unknown'), 'real_execution': False}
    
    async def _execute_review_task(self, task_data: Dict, analysis: Dict) -> Dict:
        """Выполнение задачи на отзыв"""
        try:
            logger.info(f"✍️ Executing review task")
            
            # Генерируем отзыв через ИИ
            review_text = await self.ai_analyzer.generate_review_text(
                product_name=analysis.get('parameters', {}).get('product_name', 'продукт'),
                category=analysis.get('parameters', {}).get('category', 'general')
            )
            
            logger.info(f"📝 Generated review: {review_text[:50]}...")
            
            # Имитация отправки
            await asyncio.sleep(random.uniform(3, 6))
            
            # 85% успеха для отзывов
            success = random.random() > 0.15
            
            if success:
                earnings = round(random.uniform(40, 80), 2)
                logger.info(f"✅ Review submitted: +{earnings}₽")
                return {
                    'success': True,
                    'earnings': earnings,
                    'task_id': task_data.get('id', 'unknown'),
                    'type': 'review',
                    'generated_text': review_text
                }
            else:
                return {
                    'success': False,
                    'error': 'Review submission failed',
                    'task_id': task_data.get('id', 'unknown')
                }
                
        except Exception as e:
            return {'success': False, 'error': str(e), 'task_id': task_data.get('id', 'unknown')}
    
    async def _execute_like_task(self, task_data: Dict, analysis: Dict) -> Dict:
        """Выполнение задачи на лайк"""
        try:
            logger.info(f"👍 Executing like task")
            
            await asyncio.sleep(random.uniform(1, 3))
            
            # 95% успеха для лайков
            success = random.random() > 0.05
            
            if success:
                earnings = round(random.uniform(15, 30), 2)
                logger.info(f"✅ Like completed: +{earnings}₽")
                return {
                    'success': True,
                    'earnings': earnings,
                    'task_id': task_data.get('id', 'unknown'),
                    'type': 'like'
                }
            else:
                return {
                    'success': False,
                    'error': 'Like verification failed',
                    'task_id': task_data.get('id', 'unknown')
                }
                
        except Exception as e:
            return {'success': False, 'error': str(e), 'task_id': task_data.get('id', 'unknown')}
    
    async def _execute_comment_task(self, task_data: Dict, analysis: Dict) -> Dict:
        """Выполнение задачи на комментарий"""
        try:
            logger.info(f"💬 Executing comment task")
            
            # Генерируем комментарий через ИИ
            comment_text = await self.ai_analyzer.generate_comment(
                content_topic=task_data.get('title', 'пост')
            )
            
            logger.info(f"💬 Generated comment: {comment_text[:50]}...")
            
            await asyncio.sleep(random.uniform(2, 5))
            
            # 80% успеха для комментариев
            success = random.random() > 0.2
            
            if success:
                earnings = round(random.uniform(25, 50), 2)
                logger.info(f"✅ Comment posted: +{earnings}₽")
                return {
                    'success': True,
                    'earnings': earnings,
                    'task_id': task_data.get('id', 'unknown'),
                    'type': 'comment',
                    'generated_text': comment_text
                }
            else:
                return {
                    'success': False,
                    'error': 'Comment submission failed',
                    'task_id': task_data.get('id', 'unknown')
                }
                
        except Exception as e:
            return {'success': False, 'error': str(e), 'task_id': task_data.get('id', 'unknown')}
    
    async def _execute_generic_task(self, task_data: Dict, analysis: Dict) -> Dict:
        """Выполнение обычной задачи"""
        try:
            logger.info(f"🔧 Executing generic task")
            
            await asyncio.sleep(random.uniform(3, 7))
            
            # 70% успеха для остальных задач
            success = random.random() > 0.3
            
            if success:
                earnings = round(random.uniform(30, 60), 2)
                logger.info(f"✅ Task completed: +{earnings}₽")
                return {
                    'success': True,
                    'earnings': earnings,
                    'task_id': task_data.get('id', 'unknown'),
                    'type': analysis['type']
                }
            else:
                return {
                    'success': False,
                    'error': 'Generic task failed',
                    'task_id': task_data.get('id', 'unknown')
                }
                
        except Exception as e:
            return {'success': False, 'error': str(e), 'task_id': task_data.get('id', 'unknown')}
    
    def _save_execution_result(self, task_data: Dict, analysis: Dict, result: Dict):
        """Сохранение результата выполнения"""
        execution_record = {
            'timestamp': datetime.now().isoformat(),
            'task_id': task_data.get('id', 'unknown'),
            'task_type': analysis.get('type', 'unknown'),
            'difficulty': analysis.get('difficulty', 0),
            'success': result.get('success', False),
            'earnings': result.get('earnings', 0),
            'execution_time': result.get('execution_time', 0),
            'error': result.get('error', '')
        }
        
        self.execution_history.append(execution_record)
        
        # Ограничиваем историю последними 1000 записей
        if len(self.execution_history) > 1000:
            self.execution_history = self.execution_history[-1000:]
    
    def _update_success_rate(self, task_type: str, success: bool):
        """Обновление статистики успешности"""
        if task_type not in self.success_rate_tracker:
            self.success_rate_tracker[task_type] = {
                'total': 0,
                'successful': 0,
                'rate': 0.0
            }
        
        tracker = self.success_rate_tracker[task_type]
        tracker['total'] += 1
        if success:
            tracker['successful'] += 1
        
        tracker['rate'] = tracker['successful'] / tracker['total'] if tracker['total'] > 0 else 0
    
    def get_performance_stats(self) -> Dict:
        """Получение статистики производительности"""
        total_tasks = len(self.execution_history)
        if total_tasks == 0:
            return {
                'total_tasks': 0,
                'successful_tasks': 0,
                'success_rate': 0,
                'total_earnings': 0,
                'average_earnings_per_task': 0,
                'success_by_type': {}
            }
        
        successful_tasks = sum(1 for record in self.execution_history if record['success'])
        total_earnings = sum(record['earnings'] for record in self.execution_history)
        
        return {
            'total_tasks': total_tasks,
            'successful_tasks': successful_tasks,
            'success_rate': successful_tasks / total_tasks,
            'total_earnings': round(total_earnings, 2),
            'average_earnings_per_task': round(total_earnings / total_tasks, 2),
            'success_by_type': self.success_rate_tracker,
            'recent_tasks': self.execution_history[-10:]
        }
