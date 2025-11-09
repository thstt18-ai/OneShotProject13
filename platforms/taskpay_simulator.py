
"""
TaskPay Simulator v6.7
Симуляция работы с TaskPay для тестирования архитектуры
НЕ использовать для реальной автоматизации без согласия платформы!
"""

import asyncio
import random
import logging
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import json
from pathlib import Path

logger = logging.getLogger(__name__)

@dataclass
class TaskPayTask:
    """Модель задания TaskPay"""
    id: str
    title: str
    description: str
    price: float
    complexity: str  # "simple", "medium", "hard"
    completion_time: int  # minutes
    category: str
    created_at: datetime
    
    @property
    def profit_per_hour(self) -> float:
        """Расчет доходности для приоритизации"""
        hours = max(self.completion_time / 60, 0.1)
        return self.price / hours

@dataclass
class TaskPayAccount:
    """Модель аккаунта"""
    account_id: str
    email: str
    balance: float
    rating: float
    completed_tasks: int
    is_banned: bool = False
    warmup_day: int = 0
    last_login: Optional[datetime] = None


class TaskPaySimulator:
    """
    Симулятор TaskPay для тестирования
    Эмулирует поведение платформы без реальных подключений
    """
    
    def __init__(self, email: str, password: str):
        self.email = email
        self.password = password
        self.account: Optional[TaskPayAccount] = None
        self.is_authenticated = False
        
        # Симуляция состояния
        self.available_tasks: List[TaskPayTask] = []
        self.completed_task_ids: List[str] = []
        
        # Warmup конфигурация
        self.warmup_config = self._load_warmup_config()
        
        logger.info(f"✅ TaskPay Simulator initialized for {email}")
    
    def _load_warmup_config(self) -> Dict:
        """Загрузка конфигурации прогрева"""
        return {
            1: {"max_tasks": 2, "max_earnings": 50},
            2: {"max_tasks": 3, "max_earnings": 100},
            3: {"max_tasks": 4, "max_earnings": 200},
            4: {"max_tasks": 6, "max_earnings": 400},
            5: {"max_tasks": 10, "max_earnings": 800},
            6: {"max_tasks": 15, "max_earnings": 1200},
            7: {"max_tasks": 25, "max_earnings": 2500},
        }
    
    async def login(self) -> bool:
        """Симуляция входа"""
        logger.info(f"🔐 [SIM] Logging in {self.email}...")
        
        # Симуляция задержки авторизации
        await asyncio.sleep(random.uniform(1.5, 3.0))
        
        # Создаем аккаунт если первый вход
        if not self.account:
            self.account = TaskPayAccount(
                account_id=f"sim_{self.email}",
                email=self.email,
                balance=random.uniform(10, 100),
                rating=random.uniform(4.0, 5.0),
                completed_tasks=random.randint(0, 50),
                warmup_day=1
            )
        
        self.account.last_login = datetime.now()
        self.is_authenticated = True
        
        logger.info(f"✅ [SIM] Logged in as {self.email}, balance: {self.account.balance:.2f}₽")
        return True
    
    async def logout(self):
        """Симуляция выхода"""
        self.is_authenticated = False
        logger.info("🚪 [SIM] Logged out")
    
    async def get_available_tasks(self, limit: int = 20) -> List[TaskPayTask]:
        """Симуляция получения списка заданий"""
        if not self.is_authenticated:
            raise Exception("Not authenticated")
        
        logger.info(f"🔍 [SIM] Fetching available tasks (limit: {limit})...")
        
        # Симуляция задержки загрузки
        await asyncio.sleep(random.uniform(0.5, 1.5))
        
        # Генерируем случайные задания
        task_templates = [
            ("Оценить мобильное приложение", "simple", 15, 5, "mobile"),
            ("Написать отзыв о товаре", "medium", 45, 15, "reviews"),
            ("Создать описание продукта", "medium", 60, 20, "content"),
            ("Заполнить опрос", "simple", 20, 10, "surveys"),
            ("Проверить работу сайта", "simple", 25, 8, "testing"),
            ("Написать статью 1000 слов", "hard", 120, 40, "content"),
            ("Перевести текст", "medium", 50, 18, "translation"),
            ("Найти информацию в интернете", "simple", 30, 12, "research"),
        ]
        
        self.available_tasks = []
        for i in range(min(limit, len(task_templates) * 2)):
            template = random.choice(task_templates)
            
            task = TaskPayTask(
                id=f"sim_task_{datetime.now().timestamp()}_{i}",
                title=template[0],
                description=f"Симуляция задания: {template[0]}",
                price=template[2] + random.uniform(-5, 10),
                complexity=template[1],
                completion_time=template[3],
                category=template[4],
                created_at=datetime.now()
            )
            self.available_tasks.append(task)
        
        # Сортируем по доходности
        self.available_tasks.sort(key=lambda t: t.profit_per_hour, reverse=True)
        
        logger.info(f"✅ [SIM] Found {len(self.available_tasks)} tasks")
        return self.available_tasks
    
    async def start_task(self, task: TaskPayTask) -> bool:
        """Симуляция начала задания"""
        logger.info(f"▶️ [SIM] Starting task {task.id}: {task.title}")
        
        # Проверка warmup ограничений
        warmup_limits = self.warmup_config.get(self.account.warmup_day, {})
        if self.account.completed_tasks >= warmup_limits.get("max_tasks", 999):
            logger.warning(f"⚠️ [SIM] Warmup limit reached for day {self.account.warmup_day}")
            return False
        
        # Симуляция задержки
        await asyncio.sleep(random.uniform(0.3, 0.8))
        
        return True
    
    async def submit_task(self, task: TaskPayTask, solution: Dict) -> bool:
        """Симуляция отправки решения"""
        logger.info(f"📤 [SIM] Submitting task {task.id}...")
        
        # Симуляция обработки
        await asyncio.sleep(random.uniform(0.5, 1.5))
        
        # 95% успеха в симуляции
        success = random.random() < 0.95
        
        if success:
            # Обновляем аккаунт
            self.account.balance += task.price
            self.account.completed_tasks += 1
            self.completed_task_ids.append(task.id)
            
            # Обновляем рейтинг
            self.account.rating = min(5.0, self.account.rating + random.uniform(0, 0.05))
            
            logger.info(f"✅ [SIM] Task completed! +{task.price:.2f}₽ (balance: {self.account.balance:.2f}₽)")
        else:
            logger.warning(f"❌ [SIM] Task submission failed")
        
        return success
    
    async def check_ban_status(self) -> bool:
        """Симуляция проверки бана"""
        # В симуляции баны не происходят
        return False
    
    async def withdraw(self, amount: float, wallet: str) -> str:
        """Симуляция вывода средств"""
        logger.info(f"💸 [SIM] Requesting withdrawal: {amount}₽ to {wallet}")
        
        if amount > self.account.balance:
            raise ValueError(f"Insufficient balance: {self.account.balance:.2f}₽")
        
        # Симуляция обработки
        await asyncio.sleep(random.uniform(1.0, 2.0))
        
        self.account.balance -= amount
        tx_id = f"SIM-TX-{datetime.now().timestamp()}"
        
        logger.info(f"✅ [SIM] Withdrawal initiated: {tx_id}")
        return tx_id
    
    def advance_warmup_day(self):
        """Переход на следующий день прогрева"""
        if self.account.warmup_day < 7:
            self.account.warmup_day += 1
            logger.info(f"📅 [SIM] Advanced to warmup day {self.account.warmup_day}")
    
    def get_account_stats(self) -> Dict:
        """Получить статистику аккаунта"""
        if not self.account:
            return {}
        
        warmup_limits = self.warmup_config.get(self.account.warmup_day, {})
        
        return {
            "email": self.account.email,
            "balance": round(self.account.balance, 2),
            "rating": round(self.account.rating, 2),
            "completed_tasks": self.account.completed_tasks,
            "warmup_day": self.account.warmup_day,
            "warmup_progress": f"{self.account.completed_tasks}/{warmup_limits.get('max_tasks', 0)}",
            "is_banned": self.account.is_banned,
            "last_login": self.account.last_login.isoformat() if self.account.last_login else None
        }
