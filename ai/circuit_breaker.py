
"""
AI Circuit Breaker - Защита от каскадных сбоев AI API
Реализует паттерн Circuit Breaker для стабильности системы
"""
import asyncio
import logging
import time
from typing import Callable, Any, Dict
from enum import Enum

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    """Состояния circuit breaker"""
    CLOSED = "closed"      # Нормальная работа
    OPEN = "open"          # Отключен из-за ошибок
    HALF_OPEN = "half_open"  # Тестирование восстановления


class AICircuitBreakerError(Exception):
    """Ошибка когда circuit открыт"""
    pass


class AICircuitBreaker:
    """Circuit Breaker для AI API вызовов"""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        timeout: int = 60,
        success_threshold: int = 2
    ):
        self.failure_threshold = failure_threshold  # Макс ошибок до открытия
        self.timeout = timeout  # Секунды до half-open
        self.success_threshold = success_threshold  # Успехов для закрытия
        
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = 0
        self.state = CircuitState.CLOSED
        
        self.call_count = 0
        self.error_count = 0
        
        logger.info(f"✅ Circuit Breaker initialized: threshold={failure_threshold}, timeout={timeout}s")
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Выполнить функцию через circuit breaker"""
        
        self.call_count += 1
        
        # Проверяем состояние circuit
        if self.state == CircuitState.OPEN:
            # Проверяем timeout
            if time.time() - self.last_failure_time > self.timeout:
                logger.info("🔄 Circuit переходит в HALF_OPEN для тестирования")
                self.state = CircuitState.HALF_OPEN
                self.success_count = 0
            else:
                self.error_count += 1
                raise AICircuitBreakerError(
                    f"AI Circuit is OPEN. Wait {self.timeout - (time.time() - self.last_failure_time):.0f}s"
                )
        
        try:
            # Выполняем функцию
            result = await func(*args, **kwargs)
            
            # Успех
            if self.state == CircuitState.HALF_OPEN:
                self.success_count += 1
                logger.info(f"✅ Half-open success {self.success_count}/{self.success_threshold}")
                
                if self.success_count >= self.success_threshold:
                    logger.info("✅ Circuit CLOSED - восстановление успешно")
                    self.state = CircuitState.CLOSED
                    self.failure_count = 0
                    self.success_count = 0
            
            elif self.state == CircuitState.CLOSED:
                # Сбрасываем счетчик при успехе
                if self.failure_count > 0:
                    self.failure_count = max(0, self.failure_count - 1)
            
            return result
            
        except Exception as e:
            # Ошибка
            self.failure_count += 1
            self.error_count += 1
            self.last_failure_time = time.time()
            
            logger.warning(f"⚠️ Circuit failure {self.failure_count}/{self.failure_threshold}: {e}")
            
            # Открываем circuit при достижении порога
            if self.failure_count >= self.failure_threshold:
                logger.error(f"🚨 Circuit OPEN due to {self.failure_count} failures")
                self.state = CircuitState.OPEN
            
            raise e
    
    def get_stats(self) -> Dict:
        """Получить статистику circuit breaker"""
        return {
            'state': self.state.value,
            'call_count': self.call_count,
            'error_count': self.error_count,
            'failure_count': self.failure_count,
            'success_count': self.success_count,
            'error_rate': self.error_count / max(1, self.call_count),
            'last_failure_time': self.last_failure_time
        }
    
    def reset(self):
        """Сбросить circuit breaker"""
        logger.info("🔄 Circuit breaker reset")
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = 0
