
import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class ActionType(Enum):
    """Типы действий в системе"""
    TASK_START = "task_start"
    TASK_COMPLETE = "task_complete"
    TASK_FAIL = "task_fail"
    WITHDRAWAL = "withdrawal"
    LOGIN = "login"
    LOGOUT = "logout"
    ERROR = "error"
    BAN = "ban"
    CONFIG_CHANGE = "config_change"
    AGENT_TOGGLE = "agent_toggle"
    MODE_CHANGE = "mode_change"
    SYSTEM_START = "system_start"
    SYSTEM_STOP = "system_stop"


class ActionLogger:
    """Система детального логирования всех действий"""
    
    def __init__(self, log_dir: str = "logs/actions"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        self.actions_log = []
        self.max_memory_log = 1000
        
        # Файл для текущего дня
        self.current_log_file = self._get_log_file()
        
        logger.info(f"✅ ActionLogger инициализирован: {self.current_log_file}")
    
    def _get_log_file(self) -> Path:
        """Получить путь к файлу логов для текущего дня"""
        today = datetime.now().strftime("%Y-%m-%d")
        return self.log_dir / f"actions_{today}.jsonl"
    
    async def log_action(
        self,
        action_type: ActionType,
        details: Dict,
        platform: Optional[str] = None,
        user_id: Optional[int] = None,
        success: bool = True,
        metadata: Optional[Dict] = None
    ):
        """Залогировать действие"""
        try:
            action_entry = {
                "timestamp": datetime.now().isoformat(),
                "type": action_type.value,
                "success": success,
                "details": details,
                "platform": platform,
                "user_id": user_id,
                "metadata": metadata or {}
            }
            
            # Добавить в память
            self.actions_log.append(action_entry)
            
            # Ограничить размер лога в памяти
            if len(self.actions_log) > self.max_memory_log:
                self.actions_log = self.actions_log[-self.max_memory_log:]
            
            # Записать в файл
            await self._write_to_file(action_entry)
            
            # Логирование в консоль
            emoji = "✅" if success else "❌"
            logger.info(f"{emoji} [{action_type.value}] {details.get('description', 'N/A')}")
        
        except Exception as e:
            logger.error(f"❌ Ошибка логирования действия: {e}", exc_info=True)
    
    async def _write_to_file(self, entry: Dict):
        """Записать запись в файл"""
        try:
            # Проверить, нужен ли новый файл (новый день)
            current_file = self._get_log_file()
            if current_file != self.current_log_file:
                self.current_log_file = current_file
                logger.info(f"📝 Новый файл логов: {self.current_log_file}")
            
            # Записать в JSONL формате
            with open(self.current_log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry, ensure_ascii=False) + '\n')
        
        except Exception as e:
            logger.error(f"❌ Ошибка записи в файл логов: {e}")
    
    def get_recent_actions(self, limit: int = 50, action_type: Optional[ActionType] = None) -> List[Dict]:
        """Получить последние действия"""
        actions = self.actions_log
        
        if action_type:
            actions = [a for a in actions if a['type'] == action_type.value]
        
        return actions[-limit:]
    
    def get_actions_by_platform(self, platform: str, limit: int = 50) -> List[Dict]:
        """Получить действия по платформе"""
        actions = [a for a in self.actions_log if a.get('platform') == platform]
        return actions[-limit:]
    
    def get_failed_actions(self, limit: int = 50) -> List[Dict]:
        """Получить неудачные действия"""
        actions = [a for a in self.actions_log if not a.get('success', True)]
        return actions[-limit:]
    
    async def get_statistics(self, hours: int = 24) -> Dict:
        """Получить статистику за период"""
        try:
            cutoff_time = datetime.now().timestamp() - (hours * 3600)
            
            recent_actions = [
                a for a in self.actions_log
                if datetime.fromisoformat(a['timestamp']).timestamp() > cutoff_time
            ]
            
            total = len(recent_actions)
            successful = len([a for a in recent_actions if a.get('success', True)])
            failed = total - successful
            
            # Группировка по типам
            by_type = {}
            for action in recent_actions:
                action_type = action['type']
                by_type[action_type] = by_type.get(action_type, 0) + 1
            
            # Группировка по платформам
            by_platform = {}
            for action in recent_actions:
                platform = action.get('platform')
                if platform:
                    by_platform[platform] = by_platform.get(platform, 0) + 1
            
            return {
                "period_hours": hours,
                "total_actions": total,
                "successful": successful,
                "failed": failed,
                "success_rate": (successful / total * 100) if total > 0 else 0,
                "by_type": by_type,
                "by_platform": by_platform,
                "most_common_action": max(by_type.items(), key=lambda x: x[1])[0] if by_type else None
            }
        
        except Exception as e:
            logger.error(f"❌ Ошибка получения статистики: {e}")
            return {}
    
    async def export_logs(self, days: int = 7) -> str:
        """Экспортировать логи за период"""
        try:
            all_entries = []
            
            for i in range(days):
                date = datetime.now() - timedelta(days=i)
                log_file = self.log_dir / f"actions_{date.strftime('%Y-%m-%d')}.jsonl"
                
                if log_file.exists():
                    with open(log_file, 'r', encoding='utf-8') as f:
                        for line in f:
                            try:
                                all_entries.append(json.loads(line))
                            except json.JSONDecodeError:
                                continue
            
            export_file = self.log_dir / f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(export_file, 'w', encoding='utf-8') as f:
                json.dump(all_entries, f, ensure_ascii=False, indent=2)
            
            logger.info(f"✅ Логи экспортированы: {export_file}")
            return str(export_file)
        
        except Exception as e:
            logger.error(f"❌ Ошибка экспорта логов: {e}")
            return ""
    
    async def cleanup_old_logs(self, days_to_keep: int = 30):
        """Удалить старые логи"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            deleted_count = 0
            
            for log_file in self.log_dir.glob("actions_*.jsonl"):
                try:
                    # Извлечь дату из имени файла
                    date_str = log_file.stem.replace("actions_", "")
                    file_date = datetime.strptime(date_str, "%Y-%m-%d")
                    
                    if file_date < cutoff_date:
                        log_file.unlink()
                        deleted_count += 1
                        logger.info(f"🗑️ Удален старый лог: {log_file}")
                
                except Exception as e:
                    logger.warning(f"⚠️ Ошибка обработки файла {log_file}: {e}")
            
            if deleted_count > 0:
                logger.info(f"✅ Удалено старых логов: {deleted_count}")
        
        except Exception as e:
            logger.error(f"❌ Ошибка очистки логов: {e}")


# Глобальный экземпляр
action_logger = ActionLogger()
