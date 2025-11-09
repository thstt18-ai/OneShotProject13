
"""
Тестовый скрипт для проверки логина в TaskPay
Использует реальный браузер для дебага
"""
import asyncio
import logging
import os
import sys
from dotenv import load_dotenv
from platforms.taskpay_client import TaskPayRealClient

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('logs/taskpay_login_test.log')
    ]
)

logger = logging.getLogger(__name__)

async def test_taskpay_login():
    """Тест логина в TaskPay"""
    load_dotenv()
    
    email = os.getenv('TASKPAY_EMAIL', 'test@example.com')
    password = os.getenv('TASKPAY_PASSWORD', 'test_password')
    demo_mode = os.getenv('TASKPAY_DEMO_MODE', 'true').lower() == 'true'
    proxy = os.getenv('TASKPAY_PROXY', None)
    
    print("="*70)
    print("🧪 TaskPay Login Test - Production Integration v6.7")
    print("="*70)
    print(f"📧 Email: {email}")
    print(f"🔒 Password: {'*' * len(password)}")
    print(f"🎭 Demo Mode: {demo_mode}")
    print(f"🌐 Proxy: {proxy if proxy else 'None'}")
    print("="*70)
    
    if demo_mode:
        print("\n⚠️  DEMO MODE активен!")
        print("Для реального теста установите в .env:")
        print("TASKPAY_DEMO_MODE=false")
        print("TASKPAY_EMAIL=your_real_email@example.com")
        print("TASKPAY_PASSWORD=your_real_password")
        print()
    else:
        print("\n🚀 PRODUCTION MODE - попытка реального логина")
        print("⚠️  Убедитесь, что у вас:")
        print("   1. Правильный email и пароль")
        print("   2. TaskPay доступен (проверьте сайт вручную)")
        print("   3. Установлен Playwright: pip install playwright && playwright install chromium")
        print()
        
        response = input("Продолжить? (y/n): ")
        if response.lower() != 'y':
            print("❌ Тест отменен")
            return
    
    client = TaskPayRealClient(
        email=email,
        password=password,
        proxy=proxy,
        demo_mode=demo_mode
    )
    
    try:
        print("\n🚀 Начинаем логин...")
        print("⏳ Это может занять 10-30 секунд...")
        
        session = await client.login()
        
        print("\n" + "="*70)
        print("✅ ЛОГИН УСПЕШЕН!")
        print("="*70)
        print(f"👤 User ID: {session.user_id}")
        print(f"📧 Email: {session.email}")
        print(f"💰 Balance: {session.balance}₽")
        print(f"⭐ Rating: {session.rating}")
        print(f"📊 Completed Tasks: {session.completed_tasks}")
        print(f"🔐 Auth Token: {session.token[:20]}..." if session.token else "No token")
        print("="*70)
        
        if not demo_mode:
            print("\n🔍 Проверяем получение заданий...")
            tasks = await client.get_available_tasks(limit=5)
            print(f"✅ Найдено заданий: {len(tasks)}")
            
            if tasks:
                print("\n📋 Топ-3 задания:")
                for i, task in enumerate(tasks[:3], 1):
                    print(f"\n{i}. {task.title}")
                    print(f"   💰 Цена: {task.price}₽")
                    print(f"   📁 Категория: {task.category}")
                    print(f"   ⏱️  Время: {task.completion_time} мин")
                    print(f"   📈 Доход/час: {task.profit_per_hour:.2f}₽")
            else:
                print("⚠️  Заданий не найдено (возможно, пустой список или проблема парсинга)")
            
            # Проверка статуса бана
            print("\n🔍 Проверяем статус аккаунта...")
            is_banned = await client.check_ban_status()
            if is_banned:
                print("🚨 ВНИМАНИЕ: Аккаунт заблокирован!")
            else:
                print("✅ Аккаунт активен, бана нет")
        
        print("\n✅ Тест завершен успешно!")
        
    except Exception as e:
        print("\n" + "="*70)
        print("❌ ОШИБКА ЛОГИНА")
        print("="*70)
        print(f"Тип ошибки: {type(e).__name__}")
        print(f"Сообщение: {e}")
        print("="*70)
        
        if not demo_mode:
            print("\n💡 Возможные причины:")
            print("1. Неправильный email или пароль")
            print("2. TaskPay недоступен или изменилась структура сайта")
            print("3. Cloudflare блокирует автоматизацию")
            print("4. Playwright не установлен корректно")
            print("\n🔧 Рекомендации:")
            print("1. Проверьте .env файл (TASKPAY_EMAIL, TASKPAY_PASSWORD)")
            print("2. Попробуйте зайти вручную на сайт TaskPay")
            print("3. Установите Playwright: playwright install chromium")
            print("4. Проверьте логи: logs/taskpay_login_test.log")
            print("5. Проверьте скриншот (если создался): logs/taskpay_login_error_*.png")
        
        import traceback
        print("\n📋 Полный traceback:")
        traceback.print_exc()
        
    finally:
        await client.close()
        print("\n🔚 Тест завершен")

if __name__ == "__main__":
    # Создаем директорию для логов
    os.makedirs('logs', exist_ok=True)
    
    try:
        asyncio.run(test_taskpay_login())
    except KeyboardInterrupt:
        print("\n⏹️  Тест прерван пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
        print(f"\n💥 Критическая ошибка: {e}")
