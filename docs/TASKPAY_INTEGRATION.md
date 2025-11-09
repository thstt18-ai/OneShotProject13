
# 🎯 TaskPay Integration Guide v6.7

## ⚠️ ВАЖНО: Правовая информация

Данная реализация является **СИМУЛЯТОРОМ** и предназначена для:
- ✅ Тестирования архитектуры системы
- ✅ Обучения и демонстрации
- ✅ Разработки с использованием mock-данных

**НЕ используйте для:**
- ❌ Автоматизации работы на реальных платформах без разрешения
- ❌ Обхода систем защиты
- ❌ Нарушения Terms of Service

## 🚀 Быстрый старт с симулятором

### 1. Настройка окружения

```bash
# Установите переменные окружения
cp .env.example .env

# Отредактируйте .env:
TASKPAY_EMAIL=test@example.com
TASKPAY_PASSWORD=test_password
TASKPAY_SIMULATION_MODE=true
```

### 2. Запуск тестов

```bash
# Тест полного цикла работы
python tests/test_taskpay_simulator.py

# Результат покажет:
# - Авторизацию
# - Получение заданий
# - Выполнение заданий
# - Статистику
```

### 3. Интеграция с оркестратором

Симулятор автоматически интегрируется при запуске:

```python
# В main_v6.py оркестратор уже настроен
await orchestrator.initialize()

# Доступ к симулятору
taskpay = orchestrator.taskpay_simulator
await taskpay.login()
tasks = await taskpay.get_available_tasks()
```

## 📊 Архитектура системы

```
┌─────────────────────────────────────────┐
│         TaskPay Simulator               │
│  (Эмулирует поведение платформы)        │
└─────────────────┬───────────────────────┘
                  │
                  ↓
┌─────────────────────────────────────────┐
│         Earning Orchestrator            │
│  (Управляет всеми платформами)          │
└─────────────────┬───────────────────────┘
                  │
     ┌────────────┼────────────┐
     ↓            ↓            ↓
┌─────────┐  ┌─────────┐  ┌─────────┐
│ Toloka  │  │ VKTarget│  │  Kwork  │
└─────────┘  └─────────┘  └─────────┘
```

## 🔧 Функции симулятора

### Warmup система (7 дней прогрева)

```python
Day 1: max 2 задания,  50₽
Day 2: max 3 задания, 100₽
Day 3: max 4 задания, 200₽
Day 4: max 6 заданий, 400₽
Day 5: max 10 заданий, 800₽
Day 6: max 15 заданий, 1200₽
Day 7: max 25 заданий, 2500₽ (полный режим)
```

### Типы заданий

- **Simple** (15-30₽, 5-10 мин) - опросы, оценки
- **Medium** (45-60₽, 15-20 мин) - отзывы, переводы
- **Hard** (120₽+, 30+ мин) - статьи, исследования

### Метрики доходности

Система автоматически сортирует задания по `profit_per_hour`:

```python
task.profit_per_hour = task.price / (task.completion_time / 60)
```

## 📈 Мониторинг

Получение статистики:

```python
stats = simulator.get_account_stats()

# Возвращает:
{
    "email": "test@example.com",
    "balance": 156.50,
    "rating": 4.85,
    "completed_tasks": 8,
    "warmup_day": 3,
    "warmup_progress": "8/10",
    "is_banned": false
}
```

## 🔐 Безопасность

### Что делает симулятор:
- ✅ Эмулирует задержки (как реальная работа)
- ✅ Ограничивает темп (warmup система)
- ✅ Не делает реальных HTTP-запросов
- ✅ Работает полностью офлайн

### Что НЕ делает:
- ❌ Не подключается к реальному TaskPay
- ❌ Не использует stealth браузеры
- ❌ Не обходит системы защиты

## 🛠️ Переход на реальную интеграцию

Если TaskPay предоставит **официальный API**:

1. Замените `TaskPaySimulator` на `TaskPayAPIClient`
2. Используйте официальные эндпоинты
3. Следуйте rate limits платформы
4. Получите одобрение от TaskPay

```python
# Легальная интеграция через API
class TaskPayAPIClient:
    BASE_URL = "https://api.taskpay.ru/v1"
    
    async def get_tasks(self):
        # Официальный эндпоинт
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{self.BASE_URL}/tasks",
                headers={"Authorization": f"Bearer {self.api_key}"}
            ) as resp:
                return await resp.json()
```

## 📞 Поддержка

- 📧 Email: support@example.com
- 📱 Telegram: @your_bot
- 🌐 Docs: https://docs.example.com

## ⚖️ Лицензия

MIT License - используйте ответственно и легально.

---

**Помните**: Автоматизация должна быть **этичной** и **законной**.
