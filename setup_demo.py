
#!/usr/bin/env python3
"""
Setup Demo - Настройка DEMO режима для тестирования
"""
import os
import json
from pathlib import Path

def setup_demo():
    """Настроить DEMO окружение"""
    print("\n" + "="*60)
    print("🎭 НАСТРОЙКА DEMO РЕЖИМА")
    print("="*60 + "\n")
    
    # Создать .env если не существует
    env_file = Path('.env')
    
    demo_config = {
        'TASKPAY_DEMO_MODE': 'true',
        'TASKPAY_ACCOUNTS': json.dumps([
            {"email": "demo@example.com", "password": "demo_password"}
        ]),
        'DEMO_MODE': 'true'
    }
    
    if env_file.exists():
        print("⚠️  Файл .env уже существует")
        response = input("Перезаписать? (yes/no): ")
        if response.lower() != 'yes':
            print("❌ Отменено")
            return
    
    # Записать конфигурацию
    with open('.env', 'w') as f:
        f.write("# TaskPay DEMO Configuration\n\n")
        for key, value in demo_config.items():
            f.write(f"{key}={value}\n")
    
    print("\n✅ DEMO режим настроен!")
    print("\n📋 Настроенные переменные:")
    for key, value in demo_config.items():
        if key == 'TASKPAY_ACCOUNTS':
            accounts = json.loads(value)
            print(f"   {key}: {len(accounts)} demo аккаунтов")
        else:
            print(f"   {key}: {value}")
    
    print("\n🚀 Теперь запустите систему:")
    print("   python quick_start.py")
    print("\n" + "="*60 + "\n")

if __name__ == "__main__":
    setup_demo()
