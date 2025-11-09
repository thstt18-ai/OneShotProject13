
"""
Real Earnings Verifier - Система верификации реального заработка
"""
import asyncio
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class RealEarningsVerifier:
    """Система верификации реального заработка"""
    
    def __init__(self):
        self.real_data_agent = None
        self.last_verified_balance = 0.0
        
    async def verify_earnings_after_task(self, task_id: str, expected_earnings: float) -> Dict:
        """Верификация заработка после выполнения задачи"""
        
        try:
            # Получаем реальный баланс из личного кабинета
            from ai.real_data_agent import RealDataAIAgent
            
            if not self.real_data_agent:
                # Инициализируем агента
                import os
                from utils.env_loader import load_accounts
                accounts = load_accounts()
                
                if accounts:
                    self.real_data_agent = RealDataAIAgent(
                        accounts[0]['email'],
                        accounts[0]['password']
                    )
            
            # Получаем текущий баланс
            current_balance = await self._get_current_balance()
            
            # Вычисляем реальный заработок
            actual_earnings = current_balance - self.last_verified_balance
            
            # Обновляем последний проверенный баланс
            self.last_verified_balance = current_balance
            
            # Проверяем соответствие
            is_verified = abs(actual_earnings - expected_earnings) < 0.01
            
            logger.info(f"💰 Earnings verification: expected={expected_earnings}₽, actual={actual_earnings}₽, verified={is_verified}")
            
            return {
                'verified': is_verified,
                'actual_earnings': actual_earnings,
                'expected_earnings': expected_earnings,
                'current_balance': current_balance,
                'discrepancy': abs(actual_earnings - expected_earnings)
            }
            
        except Exception as e:
            logger.error(f"Earnings verification error: {e}")
            return {
                'verified': False,
                'error': str(e),
                'actual_earnings': 0,
                'expected_earnings': expected_earnings
            }
    
    async def _get_current_balance(self) -> float:
        """Получение текущего баланса"""
        
        if not self.real_data_agent:
            return 0.0
        
        try:
            result = await self.real_data_agent.initialize_real_data_collection()
            
            if result['success']:
                return result['real_balance']
            else:
                return 0.0
                
        except Exception as e:
            logger.error(f"Balance retrieval error: {e}")
            return 0.0
    
    async def get_real_statistics(self) -> Dict:
        """Получение реальной статистики"""
        
        if not self.real_data_agent:
            return {'balance': 0, 'tasks_completed': 0, 'data_source': 'unavailable'}
        
        try:
            result = await self.real_data_agent.initialize_real_data_collection()
            
            if result['success']:
                return {
                    'balance': result['real_balance'],
                    'tasks_completed': result['real_statistics'].get('tasks_completed', 0),
                    'data_source': 'real_api',
                    'authenticity': 'VERIFIED'
                }
            else:
                return {'balance': 0, 'tasks_completed': 0, 'data_source': 'failed'}
                
        except Exception as e:
            logger.error(f"Statistics retrieval error: {e}")
            return {'balance': 0, 'tasks_completed': 0, 'data_source': 'error', 'error': str(e)}
