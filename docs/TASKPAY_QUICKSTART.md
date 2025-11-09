
# 🚀 TaskPay Production Quick Start

## Шаг 1: Установка зависимостей

```bash
# Установка Playwright для браузерной автоматизации
pip install playwright
playwright install chromium
```

## Шаг 2: Настройка .env

Скопируйте `.env.example` в `.env` и заполните:

```bash
# TaskPay credentials
TASKPAY_DEMO_MODE=false
TASKPAY_EMAIL=your_real_email@taskpay.ru
TASKPAY_PASSWORD=your_secure_password

# Опционально: прокси для безопасности
TASKPAY_PROXY=http://user:pass@proxy-server:port

# Лимиты безопасности
TASKPAY_MAX_TASKS=10
TASKPAY_MIN_DELAY=120
TASKPAY_MAX_DELAY=300
```

## Шаг 3: Тестирование логина

```bash
python test_taskpay_login.py
```

**Ожидаемый результат:**
```
✅ ЛОГИН УСПЕШЕН!
👤 User ID: your_email@taskpay.ru
💰 Balance: XXX₽
⭐ Rating: X.X
📊 Completed Tasks: XX
```

## Шаг 4: Запуск автоматического заработка

```bash
python run_taskpay_production.py
```

**Что происходит:**
1. Автологин в TaskPay
2. Получение списка заданий
3. Сортировка по доходности (₽/час)
4. Выполнение до `TASKPAY_MAX_TASKS` заданий
5. Человекоподобные задержки между заданиями
6. Финальная статистика

## Шаг 5: Интеграция в Orchestrator

Orchestrator автоматически запустит TaskPay при инициализации если:
- `TASKPAY_DEMO_MODE=false`
- Корректные credentials в `.env`

Проверка:
```bash
python main.py
# Смотрите логи: "✅ TaskPay login successful! Balance: XXX₽"
```

## 🛡️ Безопасность

### Warmup период (первые 7 дней)

**ОБЯЗАТЕЛЬНО следуйте прогреву:**

| День | Max заданий | Max заработок |
|------|-------------|---------------|
| 1    | 2           | 50₽           |
| 2    | 3           | 100₽          |
| 3    | 4           | 200₽          |
| 4    | 6           | 400₽          |
| 5    | 10          | 800₽          |
| 6    | 15          | 1200₽         |
| 7+   | 25          | 2500₽         |

**Настройка в .env:**
```bash
# День 1
TASKPAY_MAX_TASKS=2

# День 2
TASKPAY_MAX_TASKS=3

# и т.д.
```

### Рекомендации

1. ✅ Используйте **мобильные прокси** (4G/5G)
2. ✅ **Не запускайте >1 аккаунта** одновременно
3. ✅ Соблюдайте **задержки** между заданиями (2-5 минут)
4. ✅ Проверяйте **логи** ежедневно
5. ✅ Делайте **бэкапы** credentials

### Мониторинг

```bash
# Проверка логов
tail -f logs/taskpay_production_*.log

# Проверка статуса через Telegram
/status

# Проверка бана
python -c "from platforms.taskpay_client import *; import asyncio; asyncio.run(TaskPayRealClient('email', 'pass').check_ban_status())"
```

## 🆘 Troubleshooting

### Ошибка: "Email field not found"

**Причина:** TaskPay изменил структуру сайта

**Решение:**
1. Откройте TaskPay вручную в браузере
2. Найдите селектор поля email (F12 → Elements)
3. Обновите в `platforms/taskpay_client.py`:

```python
email_selectors = [
    'input[name="email"]',  # ← Обновите здесь
    'input[type="email"]',
    # ...
]
```

### Ошибка: "Login may have failed - still on login page"

**Причина:** Cloudflare или неправильные credentials

**Решение:**
1. Проверьте email/password в `.env`
2. Зайдите вручную на TaskPay - работает ли сайт?
3. Попробуйте с `headless=False` для визуального дебага:

```python
# В platforms/taskpay_client.py
self.browser = TaskPayStealthBrowser(proxy=self.proxy, headless=False)
```

### Ошибка: "Playwright not installed"

```bash
pip install playwright
playwright install chromium
```

### Высокий риск бана

**Симптомы:**
- Задания пропадают после начала
- Баланс не обновляется
- Капча при каждом логине

**Действия:**
1. 🛑 Остановите автоматизацию
2. ⏸️ Пауза 24-48 часов
3. 🔄 Смените IP (прокси)
4. 📉 Уменьшите `TASKPAY_MAX_TASKS`
5. ⏱️ Увеличьте задержки

## 📊 Ожидаемые результаты

### Demo режим
- Instant логин
- Фиктивные задания
- Нет реального заработка

### Production режим (после warmup)
- Логин: 10-30 секунд
- Задания: реальные от TaskPay
- Заработок: ~500-2500₽/день (зависит от типа заданий)

**Бан-рейт при соблюдении правил: <5%**

## 🎯 Интеграция с AI

**TODO** (в разработке):
- Автоматическое выполнение опросов (AI анализ вопросов)
- Копирайтинг через Gemini API
- Тестирование сайтов (Playwright + AI проверка)
- Скриншоты и отчеты (автогенерация)

## 📞 Поддержка

- 📋 Логи: `logs/taskpay_production_*.log`
- 📸 Скриншоты: `logs/taskpay_login_error_*.png`
- 💬 Telegram: `/support` в боте
