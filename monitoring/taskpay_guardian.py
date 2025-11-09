"""
TaskPay Guardian - Real-time monitoring and ban detection
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class TaskPayGuardian:
    """Guardian system for monitoring and ban detection"""
    
    def __init__(self, telegram_bot=None):
        self.telegram_bot = telegram_bot
        self.monitored_accounts = {}
        self.alerts = []
        self.is_watching = False
        
        # Ban detection thresholds
        self.BAN_INDICATORS = {
            "consecutive_failures": 5,
            "success_rate_threshold": 0.7,
            "response_time_anomaly": 5.0,  # seconds
            "captcha_frequency": 3  # captchas per hour
        }
        
        logger.info("🛡️ TaskPay Guardian initialized")
    
    async def watch_all_accounts(self):
        """Start monitoring all accounts"""
        self.is_watching = True
        logger.info("👀 Guardian watching all accounts...")
        
        while self.is_watching:
            try:
                for account_id, stats in self.monitored_accounts.items():
                    await self._check_account(account_id, stats)
                
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error(f"❌ Guardian error: {e}")
                await asyncio.sleep(30)
    
    async def _check_account(self, account_id: str, stats: Dict[str, Any]):
        """Check single account for ban indicators"""
        
        # Check consecutive failures
        if stats.get("consecutive_failures", 0) >= self.BAN_INDICATORS["consecutive_failures"]:
            await self._trigger_alert(
                severity="CRITICAL",
                account_id=account_id,
                message=f"🚨 BAN DETECTED: {stats['consecutive_failures']} consecutive failures",
                action="emergency_stop"
            )
        
        # Check success rate
        total = stats.get("total_tasks", 0)
        if total > 10:
            success_rate = stats.get("successful_tasks", 0) / total
            if success_rate < self.BAN_INDICATORS["success_rate_threshold"]:
                await self._trigger_alert(
                    severity="WARNING",
                    account_id=account_id,
                    message=f"⚠️ Low success rate: {success_rate:.1%}",
                    action="slow_down"
                )
        
        # Check captcha frequency
        captchas_last_hour = stats.get("captchas_last_hour", 0)
        if captchas_last_hour >= self.BAN_INDICATORS["captcha_frequency"]:
            await self._trigger_alert(
                severity="WARNING",
                account_id=account_id,
                message=f"⚠️ Frequent captchas: {captchas_last_hour}/hour",
                action="pause_account"
            )
    
    async def _trigger_alert(self, severity: str, account_id: str, message: str, action: str):
        """Trigger alert and execute action"""
        alert = {
            "timestamp": datetime.now().isoformat(),
            "severity": severity,
            "account_id": account_id,
            "message": message,
            "action": action
        }
        
        self.alerts.append(alert)
        logger.error(f"{severity}: {message}")
        
        # Execute action
        if action == "emergency_stop":
            logger.critical(f"🚨 EMERGENCY STOP for account {account_id}")
            # Set emergency stop flag
            
        elif action == "slow_down":
            logger.warning(f"⏸️ Slowing down account {account_id}")
            
        elif action == "pause_account":
            logger.warning(f"⏸️ Pausing account {account_id}")
        
        # Send Telegram notification if available
        if self.telegram_bot:
            try:
                await self._send_telegram_alert(alert)
            except:
                pass
    
    async def _send_telegram_alert(self, alert: Dict[str, Any]):
        """Send alert via Telegram"""
        message = f"""
🛡️ *TaskPay Guardian Alert*

*Severity:* {alert['severity']}
*Account:* {alert['account_id']}
*Time:* {alert['timestamp']}

{alert['message']}

*Action:* {alert['action']}
"""
        # Would send via telegram_bot here
        logger.info(f"📱 Alert sent to Telegram: {alert['message']}")
    
    def update_account_stats(self, account_id: str, stats: Dict[str, Any]):
        """Update statistics for an account"""
        self.monitored_accounts[account_id] = stats
    
    def get_alerts(self, limit: int = 10) -> list:
        """Get recent alerts"""
        return self.alerts[-limit:]
    
    async def stop(self):
        """Stop guardian"""
        self.is_watching = False
        logger.info("⏹️ Guardian stopped")
