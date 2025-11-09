
"""
Тесты для TaskPay Simulator
Демонстрируют работу системы без реальных подключений
"""

import asyncio
import logging
from platforms.taskpay_simulator import TaskPaySimulator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_full_workflow():
    """Тест полного цикла работы"""
    logger.info("🧪 Starting TaskPay Simulator Test")
    
    # Создаем симулятор
    simulator = TaskPaySimulator(
        email="test@example.com",
        password="test_password"
    )
    
    # 1. Вход
    await simulator.login()
    
    # 2. Получение заданий
    tasks = await simulator.get_available_tasks(limit=10)
    logger.info(f"📋 Получено заданий: {len(tasks)}")
    
    # 3. Выполнение топ-3 заданий
    for task in tasks[:3]:
        logger.info(f"\n{'='*60}")
        logger.info(f"💼 Задание: {task.title}")
        logger.info(f"💰 Цена: {task.price}₽")
        logger.info(f"⏱️ Время: {task.completion_time} мин")
        logger.info(f"📊 Доходность: {task.profit_per_hour:.2f}₽/час")
        
        # Начинаем задание
        if await simulator.start_task(task):
            # Симулируем выполнение
            logger.info(f"⏳ Работаю над заданием...")
            await asyncio.sleep(2)  # В реале здесь работа
            
            # Отправляем решение
            solution = {"result": "completed"}
            if await simulator.submit_task(task, solution):
                logger.info(f"✅ Задание выполнено!")
            else:
                logger.warning(f"⚠️ Задание отклонено")
        else:
            logger.warning(f"❌ Не удалось начать задание")
    
    # 4. Проверка статистики
    stats = simulator.get_account_stats()
    logger.info(f"\n{'='*60}")
    logger.info(f"📊 Итоговая статистика:")
    logger.info(f"💰 Баланс: {stats['balance']}₽")
    logger.info(f"⭐ Рейтинг: {stats['rating']}")
    logger.info(f"✅ Выполнено заданий: {stats['completed_tasks']}")
    logger.info(f"📅 День прогрева: {stats['warmup_day']}")
    
    # 5. Выход
    await simulator.logout()
    
    logger.info("\n✅ Тест завершен успешно!")


async def test_warmup_progression():
    """Тест системы прогрева"""
    logger.info("🧪 Testing Warmup System")
    
    simulator = TaskPaySimulator("warmup@example.com", "pass")
    await simulator.login()
    
    # Эмулируем 7 дней прогрева
    for day in range(1, 8):
        logger.info(f"\n{'='*60}")
        logger.info(f"📅 День {day}")
        
        simulator.account.warmup_day = day
        tasks = await simulator.get_available_tasks(5)
        
        # Пытаемся выполнить задания
        completed = 0
        for task in tasks:
            if await simulator.start_task(task):
                await asyncio.sleep(0.5)
                if await simulator.submit_task(task, {}):
                    completed += 1
        
        stats = simulator.get_account_stats()
        logger.info(f"✅ Выполнено: {completed}")
        logger.info(f"💰 Баланс: {stats['balance']:.2f}₽")
        logger.info(f"📈 Прогресс: {stats['warmup_progress']}")
    
    await simulator.logout()
    logger.info("\n✅ Warmup test completed!")


if __name__ == "__main__":
    print("=" * 80)
    print("TaskPay Simulator - Demo Mode")
    print("=" * 80)
    print("\n⚠️  Это СИМУЛЯЦИЯ - не подключается к реальному TaskPay")
    print("✅ Безопасно для тестирования архитектуры\n")
    
    # Запускаем тесты
    asyncio.run(test_full_workflow())
    print("\n" + "=" * 80 + "\n")
    asyncio.run(test_warmup_progression())
