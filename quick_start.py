
#!/usr/bin/env python3
"""
Quick Start - Быстрый запуск TaskPay системы с проверкой конфигурации
"""
import os
import sys
import asyncio
from pathlib import Path

def check_environment():
    """Проверка окружения и вывод статуса"""
    print("\n" + "="*60)
    print("🔍 ПРОВЕРКА ОКРУЖЕНИЯ")
    print("="*60 + "\n")
    
    # Проверка критических переменных
    checks = {
        "TELEGRAM_BOT_TOKEN": os.getenv('TELEGRAM_BOT_TOKEN', ''),
        "TASKPAY_ACCOUNTS": os.getenv('TASKPAY_ACCOUNTS', '[]'),
        "GEMINI_API_KEY": os.getenv('GEMINI_API_KEY', ''),
        "MASTER_KEY": os.getenv('MASTER_KEY', 'demo_key')
    }
    
    all_ok = True
    production_ready = True
    
    for key, value in checks.items():
        if key == "TASKPAY_ACCOUNTS":
            import json
            try:
                accounts = json.loads(value)
                if accounts and len(accounts) > 0:
                    # Проверка валидности аккаунтов
                    valid_count = 0
                    for i, acc in enumerate(accounts):
                        if acc.get("email") and acc.get("password"):
                            valid_count += 1
                            print(f"   ✓ Аккаунт {i+1}: {acc['email'][:3]}***@{acc['email'].split('@')[1] if '@' in acc['email'] else '***'}")
                        else:
                            print(f"   ✗ Аккаунт {i+1}: невалиден")
                    
                    if valid_count > 0:
                        print(f"✅ {key}: {valid_count} валидных аккаунтов")
                    else:
                        print(f"❌ {key}: Нет валидных аккаунтов")
                        all_ok = False
                        production_ready = False
                else:
                    print(f"⚠️  {key}: Пустой массив (будет DEMO режим)")
                    all_ok = False
                    production_ready = False
            except Exception as e:
                print(f"❌ {key}: Ошибка парсинга - {e}")
                all_ok = False
                production_ready = False
        elif not value or value == 'demo_key':
            print(f"⚠️  {key}: Не настроен")
            if key in ["TELEGRAM_BOT_TOKEN", "TASKPAY_ACCOUNTS"]:
                production_ready = False
            all_ok = False
        else:
            masked = value[:8] + "..." if len(value) > 8 else "***"
            print(f"✅ {key}: {masked}")
    
    print()
    if production_ready:
        print("✅✅✅ PRODUCTION РЕЖИМ АКТИВЕН ✅✅✅")
        print("🚀 Система будет работать с реальными аккаунтами")
    elif all_ok:
        print("✅ Базовая конфигурация OK")
    else:
        print("⚠️  DEMO РЕЖИМ (не все переменные настроены)")
        print("\n💡 Для перехода на PRODUCTION:")
        print("   1. Откройте Secrets (🔐) в левой панели Replit")
        print("   2. Добавьте TASKPAY_ACCOUNTS:")
        print('      [{"email":"your@email.com","password":"your_password"}]')
        print("   3. Добавьте TELEGRAM_BOT_TOKEN (от @BotFather)")
        print("   4. Нажмите Stop и затем Run для перезапуска")
    
    print("\n" + "="*60)
    return production_ready

def main():
    """Главная функция"""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║        🚀  TaskPay Automation System v7.0  🚀            ║
    ║              Quick Start - Быстрый запуск                 ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    # Проверка окружения
    is_production = check_environment()
    
    print("\n🚀 Запуск системы...\n")
    
    # Импорт и запуск main_taskpay
    try:
        from main_taskpay import main as taskpay_main
        asyncio.run(taskpay_main())
    except KeyboardInterrupt:
        print("\n\n⏹️  Остановка системы...")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Ошибка запуска: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
