
"""
Production Configuration для TaskPay AI System v11.0.1
Оптимизированные настройки для максимальной эффективности
"""
import os


class ProductionConfig:
    """Финальная production конфигурация"""
    
    # AI Optimization
    AI_MODE = "production"
    AI_OPTIMIZATION_LEVEL = "maximum"
    AI_LEARNING_RATE = 0.001
    
    # Circuit Breaker
    CIRCUIT_BREAKER_THRESHOLD = 3
    CIRCUIT_BREAKER_TIMEOUT = 30
    CIRCUIT_BREAKER_SUCCESS_THRESHOLD = 2
    
    # Performance
    MAX_CONCURRENT_TASKS = 10
    TASK_EXECUTION_TIMEOUT = 180
    RETRY_ATTEMPTS = 3
    RETRY_BACKOFF_FACTOR = 2
    
    # Monitoring
    METRICS_COLLECTION_INTERVAL = 30
    ALERT_THRESHOLD_SUCCESS_RATE = 0.85
    ALERT_THRESHOLD_EARNINGS_DROP = 0.20
    
    # Security
    ENCRYPTION_ENABLED = True
    ZERO_KNOWLEDGE_MODE = True
    BEHAVIORAL_RANDOMIZATION = True
    
    # Gemini Fine-tuning
    GEMINI_MODEL = 'gemini-1.5-flash-001'
    GEMINI_TEMPERATURE = 0.6
    GEMINI_TOP_P = 0.85
    GEMINI_TOP_K = 50
    GEMINI_MAX_OUTPUT_TOKENS = 2048
    
    # Behavioral Parameters
    TYPING_SPEED_WPM = 45
    THINKING_TIME_MIN = 2
    THINKING_TIME_MAX = 8
    ERROR_RATE = 0.02
    CORRECTION_TIME = 1.5
    
    @classmethod
    def get_config(cls):
        """Получить конфигурацию с учетом переменных окружения"""
        return {
            'ai_mode': os.getenv('AI_MODE', cls.AI_MODE),
            'optimization_level': os.getenv('AI_OPTIMIZATION_LEVEL', cls.AI_OPTIMIZATION_LEVEL),
            'circuit_breaker_threshold': int(os.getenv('CIRCUIT_BREAKER_THRESHOLD', cls.CIRCUIT_BREAKER_THRESHOLD)),
            'max_concurrent_tasks': int(os.getenv('MAX_CONCURRENT_TASKS', cls.MAX_CONCURRENT_TASKS)),
            'encryption_enabled': os.getenv('ENCRYPTION_ENABLED', str(cls.ENCRYPTION_ENABLED)).lower() == 'true'
        }
