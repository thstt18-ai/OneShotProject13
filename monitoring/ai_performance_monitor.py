
"""
AI Performance Monitor - Real-time мониторинг производительности
"""
import asyncio
import logging
import time
from typing import Dict
from datetime import datetime

logger = logging.getLogger(__name__)


class AIProductionMonitor:
    """Мониторинг производительности AI в production"""
    
    def __init__(self):
        self.metrics = {
            'ai_decisions_per_minute': 0,
            'ai_success_rate': 0.0,
            'circuit_breaker_state': 'CLOSED',
            'fallback_usage_rate': 0.0,
            'average_response_time': 0.0,
            'error_rate': 0.0,
            'earnings_per_hour': 0.0
        }
        
        self.alerts = {
            'success_rate_low': {'threshold': 0.85, 'enabled': True},
            'earnings_drop': {'threshold': 0.20, 'enabled': True},
            'circuit_breaker_open': {'enabled': True},
            'ai_api_unavailable': {'enabled': True}
        }
        
        self.is_running = False
        self.metrics_history = []
    
    async def start_real_time_monitoring(self):
        """Запуск real-time мониторинга"""
        if self.is_running:
            logger.warning("⚠️ Мониторинг уже запущен")
            return
        
        self.is_running = True
        logger.info("✅ Production мониторинг запущен")
        
        asyncio.create_task(self._collect_metrics_loop())
        asyncio.create_task(self._check_alerts_loop())
    
    async def stop_monitoring(self):
        """Остановка мониторинга"""
        self.is_running = False
        logger.info("⏸️ Production мониторинг остановлен")
    
    async def _collect_metrics_loop(self):
        """Цикл сбора метрик"""
        while self.is_running:
            try:
                current_metrics = await self._collect_current_metrics()
                self._update_aggregated_metrics(current_metrics)
                await self._detect_anomalies(current_metrics)
                
                await asyncio.sleep(10)
                
            except Exception as e:
                logger.error(f"Metrics collection error: {e}")
                await asyncio.sleep(30)
    
    async def _check_alerts_loop(self):
        """Цикл проверки алертов"""
        while self.is_running:
            try:
                for alert_name, alert_config in self.alerts.items():
                    if alert_config['enabled']:
                        if await self._check_alert_condition(alert_name, alert_config):
                            await self._trigger_alert(alert_name, alert_config)
                
                await asyncio.sleep(60)
                
            except Exception as e:
                logger.error(f"Alert checking error: {e}")
                await asyncio.sleep(300)
    
    async def _collect_current_metrics(self) -> Dict:
        """Сбор текущих метрик"""
        return {
            'timestamp': time.time(),
            'ai_decisions': self.metrics['ai_decisions_per_minute'],
            'success_rate': self.metrics['ai_success_rate'],
            'circuit_state': self.metrics['circuit_breaker_state']
        }
    
    def _update_aggregated_metrics(self, current_metrics: Dict):
        """Обновление агрегированных метрик"""
        self.metrics_history.append(current_metrics)
        if len(self.metrics_history) > 1000:
            self.metrics_history = self.metrics_history[-1000:]
    
    async def _detect_anomalies(self, current_metrics: Dict):
        """Обнаружение аномалий"""
        if current_metrics.get('success_rate', 1.0) < 0.80:
            logger.warning(f"⚠️ Низкий success rate: {current_metrics['success_rate']:.1%}")
    
    async def _check_alert_condition(self, alert_name: str, alert_config: Dict) -> bool:
        """Проверка условия алерта"""
        if alert_name == 'success_rate_low':
            return self.metrics['ai_success_rate'] < alert_config['threshold']
        elif alert_name == 'circuit_breaker_open':
            return self.metrics['circuit_breaker_state'] == 'OPEN'
        return False
    
    async def _trigger_alert(self, alert_name: str, alert_config: Dict):
        """Отправка алерта"""
        logger.error(f"🚨 ALERT: {alert_name} - {self.metrics}")
    
    def get_current_metrics(self) -> Dict:
        """Получить текущие метрики"""
        return self.metrics.copy()
    
    def update_metric(self, metric_name: str, value: float):
        """Обновить метрику"""
        if metric_name in self.metrics:
            self.metrics[metric_name] = value
