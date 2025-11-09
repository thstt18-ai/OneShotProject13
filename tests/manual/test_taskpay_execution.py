
#!/usr/bin/env python3
"""
Тестовый скрипт для проверки автоматического выполнения заданий TaskPay
"""
import asyncio
import logging
import os
import sys
from dotenv import load_dotenv

# Настройка логирования
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('logs/taskpay_execution_test.log')
    ]
)

logger = logging.getLogger(__name__)

async def test_task_execution():
    """Тест полного цикла: логин → получение заданий → выполнение"""
    load_dotenv()
    
    from platforms.taskpay_client import TaskPayRealClient
    
    email = os.getenv('TASKPAY_EMAIL', 'test@example.com')
    password = os.getenv('TASKPAY_PASSWORD', 'test_password')
    demo_mode = os.getenv('TASKPAY_DEMO_MODE', 'true').lower() == 'true'
    
    print("="*70)
    print("🧪 TaskPay Execution Test - Полный цикл")
    print("="*70)
    print(f"📧 Email: {email}")
    print(f"🎭 Demo Mode: {demo_mode}")
    print("="*70)
    
    if not demo_mode:
        response = input("\n⚠️  PRODUCTION MODE! Продолжить? (y/n): ")
        if response.lower() != 'y':
            print("❌ Тест отменен")
            return
    
    client = TaskPayRealClient(
        email=email,
        password=password,
        demo_mode=demo_mode
    )
    
    try:
        # 1. Логин
        print("\n🔐 Шаг 1/3: Логин...")
        session = await client.login()
        print(f"✅ Логин успешен! Balance: {session.balance}₽")
        
        # 2. Получение заданий
        print("\n🔍 Шаг 2/3: Получение заданий...")
        tasks = await client.get_available_tasks(limit=5)
        print(f"✅ Найдено заданий: {len(tasks)}")
        
        if not tasks:
            print("⚠️  Нет доступных заданий для теста")
            return
        
        # Показываем топ-3
        print("\n📋 Топ-3 задания по доходности:")
        tasks.sort(key=lambda t: t.profit_per_hour, reverse=True)
        
        for i, task in enumerate(tasks[:3], 1):
            print(f"\n{i}. {task.title}")
            print(f"   💰 Цена: {task.price}₽")
            print(f"   📁 Категория: {task.category}")
            print(f"   📈 Доход/час: {task.profit_per_hour:.2f}₽/ч")
        
        # 3. Выполнение первого задания
        test_task = tasks[0]
        print(f"\n🚀 Шаг 3/3: Тестовое выполнение задания '{test_task.title}'...")
        
        if demo_mode:
            print("ℹ️  Demo режим - генерация тестовых данных...")
            solution_data = {
                "comment": "Тестовый комментарий",
                "rating": 5
            }
        else:
            # Production - генерация реальных данных
            from run_taskpay_production import TaskPayProductionRunner
            runner = TaskPayProductionRunner()
            solution_data = runner._generate_solution(test_task)
            
            print(f"✅ Сгенерированы данные решения:")
            for key, value in solution_data.items():
                if len(str(value)) > 50:
                    print(f"   {key}: {str(value)[:50]}...")
                else:
                    print(f"   {key}: {value}")
        
        # Выполнение
        print("\n⏳ Выполнение задания...")
        success = await client.execute_task(test_task.id, solution_data)
        
        if success:
            print("\n" + "="*70)
            print("✅ ЗАДАНИЕ ВЫПОЛНЕНО УСПЕШНО!")
            print("="*70)
            print(f"💰 Заработано: {test_task.price}₽")
            print(f"📊 Новый баланс: {session.balance + test_task.price}₽")
            print("="*70)
        else:
            print("\n" + "="*70)
            print("❌ ЗАДАНИЕ НЕ ПРИНЯТО")
            print("="*70)
            print("Возможные причины:")
            print("1. Неправильно заполнена форма")
            print("2. Задание уже выполнено другим пользователем")
            print("3. Не пройдена проверка качества")
            print("Проверьте логи и скриншоты в logs/")
            print("="*70)
        
    except Exception as e:
        print("\n" + "="*70)
        print("❌ ОШИБКА ТЕСТА")
        print("="*70)
        print(f"Тип: {type(e).__name__}")
        print(f"Сообщение: {e}")
        print("="*70)
        
        import traceback
        traceback.print_exc()
        
    finally:
        await client.close()
        print("\n✅ Тест завершен")

if __name__ == "__main__":
    os.makedirs('logs', exist_ok=True)
    
    try:
        asyncio.run(test_task_execution())
    except KeyboardInterrupt:
        print("\n⏹️  Тест прерван")
    except Exception as e:
        logger.critical(f"💥 Критическая ошибка: {e}", exc_info=True)
