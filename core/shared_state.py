"""
Shared state for all TaskPay components
"""
import asyncio
from typing import Dict, Any
from datetime import datetime


class SharedState:
    """Thread-safe shared state for metrics and status"""
    
    def __init__(self):
        self._lock = asyncio.Lock()
        self._state = {
            "balance": 0.0,
            "tasks_completed": 0,
            "tasks_failed": 0,
            "active_workers": 0,
            "ban_detected": False,
            "workers": {},
            "last_update": datetime.now().isoformat()
        }
    
    async def update(self, updates: Dict[str, Any]):
        """Update state safely"""
        async with self._lock:
            self._state.update(updates)
            self._state["last_update"] = datetime.now().isoformat()
    
    async def get(self) -> Dict[str, Any]:
        """Get current state"""
        async with self._lock:
            return self._state.copy()
    
    async def increment(self, key: str, value: float = 1.0):
        """Increment a numeric value"""
        async with self._lock:
            self._state[key] = self._state.get(key, 0) + value
            self._state["last_update"] = datetime.now().isoformat()
    
    async def set(self, key: str, value: Any):
        """Set a single value"""
        async with self._lock:
            self._state[key] = value
            self._state["last_update"] = datetime.now().isoformat()


_global_state = None

def get_shared_state() -> SharedState:
    """Get or create global shared state"""
    global _global_state
    if _global_state is None:
        _global_state = SharedState()
    return _global_state
