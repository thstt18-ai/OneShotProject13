
"""
Secrets Checker - проверка всех необходимых секретов при старте
"""
import os
import logging
import json

logger = logging.getLogger(__name__)


class SecretsChecker:
    """Проверка наличия всех необходимых секретов"""
    
    REQUIRED_SECRETS = {
        'TELEGRAM_BOT_TOKEN': 'Токен Telegram бота от @BotFather',
        'TELEGRAM_ADMIN_ID': 'Ваш Telegram ID (получить в @userinfobot)',
        'MASTER_KEY': 'Ключ доступа к веб-панели',
        'TASKPAY_ACCOUNTS': 'JSON массив с аккаунтами TaskPay',
    }
    
    RECOMMENDED_SECRETS = {
        'ADMIN_PIN_CODE': 'PIN-код для подтверждения операций (4-6 цифр)',
        'EMERGENCY_CONTACTS': 'Список Telegram ID для экстренных уведомлений',
        'GEMINI_API_KEY': 'API ключ Google Gemini для генерации контента',
    }
    
    OPTIONAL_SECRETS = {
        'PROXY_MOSCOW': 'Прокси для Москвы (через запятую). По умолчанию из config/proxies.txt',
        'PROXY_SPB': 'Прокси для СПб (через запятую). По умолчанию из config/proxies.txt',
        'REDIS_URL': 'URL подключения к Redis (по умолчанию: redis://localhost:6379)',
        'WARMUP_MODE': 'Режим прогрева аккаунтов (true/false)',
        'MAX_EARNINGS_PER_DAY': 'Максимальный заработок в день (₽)',
        'MAX_TASKS_PER_DAY': 'Максимум заданий в день',
        'DEMO_MODE': 'Демо режим без реальных аккаунтов (true/false)',
    }
    
    @staticmethod
    def check_all() -> dict:
        """Проверить все секреты и вернуть отчет"""
        report = {
            'required_missing': [],
            'recommended_missing': [],
            'optional_missing': [],
            'invalid': [],
            'all_ok': True
        }
        
        print("\n" + "="*60)
        print("🔍 ПРОВЕРКА СЕКРЕТОВ")
        print("="*60)
        
        # Проверка обязательных
        print("\n📌 ОБЯЗАТЕЛЬНЫЕ СЕКРЕТЫ:")
        for key, description in SecretsChecker.REQUIRED_SECRETS.items():
            value = os.getenv(key)
            if not value or value == '':
                print(f"   ❌ {key} - НЕ УСТАНОВЛЕН")
                print(f"      └─ {description}")
                report['required_missing'].append(key)
                report['all_ok'] = False
            else:
                # Валидация значений
                is_valid, error = SecretsChecker._validate_secret(key, value)
                if is_valid:
                    masked_value = SecretsChecker._mask_value(key, value)
                    print(f"   ✅ {key} = {masked_value}")
                else:
                    print(f"   ⚠️ {key} - НЕКОРРЕКТНОЕ ЗНАЧЕНИЕ")
                    print(f"      └─ {error}")
                    report['invalid'].append({key: error})
                    report['all_ok'] = False
        
        # Проверка рекомендуемых
        print("\n💡 РЕКОМЕНДУЕМЫЕ СЕКРЕТЫ:")
        for key, description in SecretsChecker.RECOMMENDED_SECRETS.items():
            value = os.getenv(key)
            if not value or value == '':
                print(f"   ⚠️ {key} - не установлен")
                print(f"      └─ {description}")
                report['recommended_missing'].append(key)
            else:
                masked_value = SecretsChecker._mask_value(key, value)
                print(f"   ✅ {key} = {masked_value}")
        
        # Проверка опциональных
        print("\n🔧 ОПЦИОНАЛЬНЫЕ СЕКРЕТЫ:")
        for key, description in SecretsChecker.OPTIONAL_SECRETS.items():
            value = os.getenv(key)
            if value and value != '':
                masked_value = SecretsChecker._mask_value(key, value)
                print(f"   ✅ {key} = {masked_value}")
            else:
                print(f"   ⚪ {key} - используется по умолчанию")
        
        print("\n" + "="*60)
        
        if report['all_ok']:
            print("✅ ВСЕ ОБЯЗАТЕЛЬНЫЕ СЕКРЕТЫ НАСТРОЕНЫ КОРРЕКТНО!")
        else:
            print("❌ ОБНАРУЖЕНЫ ПРОБЛЕМЫ С СЕКРЕТАМИ!")
            print("\n📝 ЧТО ДЕЛАТЬ:")
            print("1. Откройте Secrets (🔐 на левой панели Replit)")
            print("2. Добавьте недостающие секреты:")
            for key in report['required_missing']:
                print(f"   • {key}: {SecretsChecker.REQUIRED_SECRETS[key]}")
        
        print("="*60 + "\n")
        
        return report
    
    @staticmethod
    def _validate_secret(key: str, value: str) -> tuple:
        """Валидация конкретного секрета"""
        
        if key == 'TELEGRAM_BOT_TOKEN':
            if not value or len(value) < 40:
                return False, "Токен слишком короткий. Получите у @BotFather"
            if ':' not in value:
                return False, "Неверный формат токена"
        
        elif key == 'TELEGRAM_ADMIN_ID':
            try:
                int(value)
            except ValueError:
                return False, "ID должен быть числом"
        
        elif key == 'TASKPAY_ACCOUNTS':
            try:
                accounts = json.loads(value)
                if not isinstance(accounts, list) or len(accounts) == 0:
                    return False, "Должен быть JSON массив с хотя бы 1 аккаунтом"
                for acc in accounts:
                    if 'email' not in acc or 'password' not in acc:
                        return False, "Каждый аккаунт должен содержать email и password"
            except json.JSONDecodeError:
                return False, "Неверный JSON формат"
        
        elif key == 'MASTER_KEY':
            if len(value) < 20:
                return False, "Ключ должен быть минимум 20 символов"
        
        return True, None
    
    @staticmethod
    def _mask_value(key: str, value: str) -> str:
        """Маскировка значения для безопасного отображения"""
        
        # Полностью скрывать токены и пароли
        if key in ['TELEGRAM_BOT_TOKEN', 'GEMINI_API_KEY', 'ADMIN_PIN_CODE']:
            return '***' + value[-4:] if len(value) > 4 else '****'
        
        # Показывать только длину для прокси и аккаунтов
        if key in ['PROXY_MOSCOW', 'PROXY_SPB']:
            proxies = [p.strip() for p in value.split(',') if p.strip()]
            return f"{len(proxies)} прокси"
        
        if key == 'TASKPAY_ACCOUNTS':
            try:
                accounts = json.loads(value)
                return f"{len(accounts)} аккаунтов"
            except:
                return "некорректный формат"
        
        if key == 'EMERGENCY_CONTACTS':
            contacts = [c.strip() for c in value.split(',') if c.strip()]
            return f"{len(contacts)} контактов"
        
        # Для остальных показывать как есть
        return value


if __name__ == '__main__':
    SecretsChecker.check_all()
