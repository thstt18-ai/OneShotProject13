#!/usr/bin/env python3
"""
Emergency Resume - Resume operations after emergency stop
"""
import sys
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def emergency_resume():
    """Resume operations after emergency stop"""
    logger.info("🔄 EMERGENCY RESUME")
    
    try:
        emergency_file = "data/EMERGENCY_STOP"
        
        if not os.path.exists(emergency_file):
            logger.warning("⚠️ No emergency stop flag found")
            return False
        
        os.remove(emergency_file)
        logger.info(f"✅ Emergency flag removed: {emergency_file}")
        logger.info("🚀 Operations can now resume. Restart the system.")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to resume: {e}")
        return False


if __name__ == "__main__":
    print("\n🔄 EMERGENCY RESUME - TaskPay Operations\n")
    
    if emergency_resume():
        print("\n✅ Emergency stop cleared. You can restart the system now.")
        sys.exit(0)
    else:
        print("\n❌ Failed to clear emergency stop")
        sys.exit(1)
