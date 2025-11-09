
#!/usr/bin/env python3
"""
Real Mode Activation Script - Активация реального режима работы
"""
import asyncio
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def activate_real_mode():
    """Активация реального режима"""
    
    logger.info("="*60)
    logger.info("🚀 АКТИВАЦИЯ РЕАЛЬНОГО РЕЖИМА РАБОТЫ")
    logger.info("="*60)
    
    try:
        # 1. Import emergency activator
        from core.emergency_real_mode import EmergencyRealModeActivator
        
        activator = EmergencyRealModeActivator()
        
        # 2. Activate real mode
        result = await activator.emergency_activate_real_mode()
        
        # 3. Display results
        if result['status'] == 'success':
            logger.info("\n" + "="*60)
            logger.info("✅ РЕАЛЬНЫЙ РЕЖИМ УСПЕШНО АКТИВИРОВАН!")
            logger.info("="*60)
            logger.info(f"Исправленные компоненты: {len(result['components_fixed'])}")
            
            for component in result['components_fixed']:
                logger.info(f"  ✅ {component}")
            
            logger.info("\n📊 Статус:")
            logger.info(f"  - Mode switched: {result['mode_switched']}")
            logger.info(f"  - Fake components disabled: {result['fake_components_disabled']}")
            logger.info(f"  - Real components activated: {result['real_components_activated']}")
            logger.info(f"  - Real earning activated: {result['real_earning_activated']}")
            
            logger.info("\n🚀 Следующие шаги:")
            logger.info("  1. Перезапустите систему: python main_real.py")
            logger.info("  2. Проверьте реальный баланс в Telegram боте")
            logger.info("  3. Начните выполнение реальных задач")
            
            return True
        else:
            logger.error("\n" + "="*60)
            logger.error("❌ АКТИВАЦИЯ РЕАЛЬНОГО РЕЖИМА НЕ УДАЛАСЬ")
            logger.error("="*60)
            logger.error(f"Ошибка: {result.get('error')}")
            logger.error(f"Исправлено компонентов: {len(result.get('components_fixed', []))}")
            
            return False
            
    except Exception as e:
        logger.error(f"❌ Critical error during activation: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    success = asyncio.run(activate_real_mode())
    sys.exit(0 if success else 1)
