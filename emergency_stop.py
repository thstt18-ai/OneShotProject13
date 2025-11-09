#!/usr/bin/env python3
"""
Emergency Stop - Immediately halt all TaskPay operations
"""
import sys
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def emergency_stop():
    """Emergency stop all operations"""
    logger.critical("🚨 EMERGENCY STOP TRIGGERED")
    
    try:
        # Set emergency stop flag
        emergency_file = "data/EMERGENCY_STOP"
        os.makedirs("data", exist_ok=True)
        with open(emergency_file, 'w') as f:
            f.write(f"Emergency stop at {os.times()}")
        
        logger.info(f"✅ Emergency flag set: {emergency_file}")
        logger.info("🛑 All workers will stop on next check")
        logger.info("🔄 To resume: delete data/EMERGENCY_STOP and restart")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to set emergency stop: {e}")
        return False


if __name__ == "__main__":
    print("\n🚨 EMERGENCY STOP - TaskPay Operations\n")
    confirm = input("Are you sure you want to stop all operations? (yes/no): ")
    
    if confirm.lower() == "yes":
        if emergency_stop():
            print("\n✅ Emergency stop activated successfully")
            sys.exit(0)
        else:
            print("\n❌ Failed to activate emergency stop")
            sys.exit(1)
    else:
        print("\n❌ Emergency stop cancelled")
        sys.exit(0)
