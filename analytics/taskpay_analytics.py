"""
TaskPay Analytics - Metrics and reporting
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List
from pathlib import Path

logger = logging.getLogger(__name__)


class TaskPayAnalytics:
    """Analytics and metrics for TaskPay operations"""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        self.metrics_file = self.data_dir / "taskpay_metrics.json"
        self.metrics = self._load_metrics()
        
        logger.info("📊 TaskPay Analytics initialized")
    
    def _load_metrics(self) -> Dict[str, Any]:
        """Load existing metrics or create new"""
        if self.metrics_file.exists():
            with open(self.metrics_file) as f:
                return json.load(f)
        
        return {
            "total_earnings": 0.0,
            "total_tasks_completed": 0,
            "total_tasks_failed": 0,
            "accounts": {},
            "daily_history": [],
            "hourly_distribution": {str(h): 0 for h in range(24)},
            "first_run": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat()
        }
    
    def _save_metrics(self):
        """Save metrics to file"""
        self.metrics["last_updated"] = datetime.now().isoformat()
        with open(self.metrics_file, 'w') as f:
            json.dump(self.metrics, f, indent=2)
    
    def record_task_completion(self, account_id: str, task_id: str, earned: float, duration: int):
        """Record successful task completion"""
        self.metrics["total_earnings"] += earned
        self.metrics["total_tasks_completed"] += 1
        
        # Update account stats
        if account_id not in self.metrics["accounts"]:
            self.metrics["accounts"][account_id] = {
                "total_earned": 0.0,
                "tasks_completed": 0,
                "tasks_failed": 0,
                "average_duration": 0
            }
        
        acc = self.metrics["accounts"][account_id]
        acc["total_earned"] += earned
        acc["tasks_completed"] += 1
        
        # Update hourly distribution
        hour = datetime.now().hour
        self.metrics["hourly_distribution"][str(hour)] += 1
        
        self._save_metrics()
        logger.info(f"✅ Task {task_id}: +{earned:.2f}₽ (total: {self.metrics['total_earnings']:.2f}₽)")
    
    def record_task_failure(self, account_id: str, task_id: str, reason: str):
        """Record task failure"""
        self.metrics["total_tasks_failed"] += 1
        
        if account_id in self.metrics["accounts"]:
            self.metrics["accounts"][account_id]["tasks_failed"] += 1
        
        self._save_metrics()
        logger.warning(f"⚠️ Task {task_id} failed: {reason}")
    
    def get_daily_summary(self) -> Dict[str, Any]:
        """Get summary for today"""
        today = datetime.now().date().isoformat()
        
        # Filter today's data
        return {
            "date": today,
            "total_earnings": self.metrics["total_earnings"],
            "tasks_completed": self.metrics["total_tasks_completed"],
            "tasks_failed": self.metrics["total_tasks_failed"],
            "success_rate": self._calculate_success_rate(),
            "top_earning_hour": self._get_top_hour()
        }
    
    def _calculate_success_rate(self) -> float:
        """Calculate success rate"""
        total = self.metrics["total_tasks_completed"] + self.metrics["total_tasks_failed"]
        if total == 0:
            return 0.0
        return (self.metrics["total_tasks_completed"] / total) * 100
    
    def _get_top_hour(self) -> int:
        """Get hour with most tasks"""
        hourly = self.metrics["hourly_distribution"]
        return int(max(hourly, key=hourly.get))
    
    def get_account_stats(self, account_id: str) -> Dict[str, Any]:
        """Get stats for specific account"""
        return self.metrics["accounts"].get(account_id, {})
    
    def export_report(self, filename: str = None) -> str:
        """Export full report"""
        if not filename:
            filename = f"taskpay_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        report_path = self.data_dir / filename
        with open(report_path, 'w') as f:
            json.dump(self.metrics, f, indent=2)
        
        logger.info(f"📄 Report exported: {report_path}")
        return str(report_path)
