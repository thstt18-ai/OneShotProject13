
#!/usr/bin/env python3
"""
Тест автономной системы ProxyManager
"""
import asyncio
import logging
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from automation.proxy_manager import ProxyManager

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def test_proxy_manager():
    """Тестирование ProxyManager"""
    
    logger.info("="*60)
    logger.info("🧪 ТЕСТ АВТОНОМНОЙ СИСТЕМЫ PROXY MANAGER")
    logger.info("="*60)
    
    # Создаем менеджер
    pm = ProxyManager()
    
    # 1. Проверяем начальное состояние
    logger.info("\n📊 Начальное состояние:")
    stats = pm.get_stats()
    logger.info(f"   Всего прокси: {stats['total']}")
    logger.info(f"   Активных: {stats['active']}")
    logger.info(f"   Заблокированных: {stats['blocked']}")
    
    # 2. Принудительная проверка всех прокси
    logger.info("\n🔍 Запускаем проверку всех прокси...")
    check_result = await pm.force_check_now()
    logger.info(f"   ✅ Результат проверки:")
    logger.info(f"      Всего: {check_result['total']}")
    logger.info(f"      Рабочих: {check_result['working']}")
    logger.info(f"      Нерабочих: {check_result['failed']}")
    
    # 3. Проверяем статистику после проверки
    logger.info("\n📊 Состояние после проверки:")
    stats = pm.get_stats()
    logger.info(f"   Всего прокси: {stats['total']}")
    logger.info(f"   Рабочих: {stats['working']}")
    logger.info(f"   Последняя проверка: {stats['last_check']}")
    
    # 4. Если мало рабочих прокси, запускаем поиск
    if stats['working'] < 5:
        logger.info("\n🔍 Мало рабочих прокси, запускаем автопоиск...")
        found_count = await pm.force_search_now()
        logger.info(f"   ✅ Найдено новых прокси: {found_count}")
    
    # 5. Тестируем ротацию
    logger.info("\n🔄 Тестирование ротации прокси:")
    for i in range(5):
        current = pm.get_current_proxy()
        if current:
            logger.info(f"   {i+1}. {current['address']} (успехов: {current['successes']}, провалов: {current['failures']})")
            pm.rotate_proxy()
        else:
            logger.warning(f"   {i+1}. Нет доступных прокси")
    
    # 6. Финальная статистика
    logger.info("\n📊 ФИНАЛЬНАЯ СТАТИСТИКА:")
    stats = pm.get_stats()
    for key, value in stats.items():
        logger.info(f"   {key}: {value}")
    
    logger.info("\n" + "="*60)
    logger.info("✅ ТЕСТ ЗАВЕРШЕН")
    logger.info("="*60)
    logger.info("\nℹ️  Фоновые задачи продолжат работать:")
    logger.info("   • Автопроверка каждые 5 минут")
    logger.info("   • Автопоиск каждые 30 минут (или при нехватке прокси)")
    
    # Даем время фоновым задачам поработать
    logger.info("\n⏳ Ждем 2 минуты для демонстрации фоновой работы...")
    await asyncio.sleep(120)


if __name__ == '__main__':
    try:
        asyncio.run(test_proxy_manager())
    except KeyboardInterrupt:
        logger.info("\n🛑 Тест прерван пользователем")
    except Exception as e:
        logger.error(f"\n❌ Ошибка теста: {e}", exc_info=True)
