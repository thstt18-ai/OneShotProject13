
# 🚀 Быстрый запуск TaskPay System

## Вариант 1: DEMO режим (для тестирования)

```bash
# Настройка DEMO окружения
python setup_demo.py

# Запуск системы
python quick_start.py
```

## Вариант 2: PRODUCTION режим

### Шаг 1: Настройка Secrets

Откройте **Secrets** в левой панели Replit и добавьте:

```
TELEGRAM_BOT_TOKEN=ваш_токен_от_@BotFather
TASKPAY_ACCOUNTS=[{"email":"your@email.com","password":"your_password"}]
GEMINI_API_KEY=ваш_api_ключ_gemini
MASTER_KEY=сгенерируйте_криптографический_ключ
```

### Шаг 2: Запуск

Нажмите кнопку **Run** или выполните:

```bash
python quick_start.py
```

## Что запускается

1. ✅ **Worker Pool** - воркеры для TaskPay
2. ✅ **Guardian** - мониторинг безопасности
3. ✅ **Analytics** - сбор метрик
4. ✅ **Web Dashboard** - панель управления (порт 8080)
5. ✅ **Telegram Bot** - управление через Telegram

## Доступ к системе

- 🌐 **Web Dashboard**: http://0.0.0.0:8080
- 🤖 **Telegram Bot**: отправьте `/start` вашему боту
- 📊 **Логи**: `logs/taskpay_orchestrator.log`

## Проверка статуса

```bash
# Проверка окружения
python quick_start.py

# Просмотр логов
tail -f logs/taskpay_orchestrator.log
```

## Остановка системы

- Нажмите **Stop** в Replit
- Или `Ctrl+C` в терминале

## Troubleshooting

### ⚠️ "No accounts found"
- Настройте `TASKPAY_ACCOUNTS` в Secrets
- Или используйте DEMO режим: `python setup_demo.py`

### ⚠️ "Telegram Bot disabled"
- Добавьте `TELEGRAM_BOT_TOKEN` в Secrets
- Получите токен у [@BotFather](https://t.me/BotFather)

### ⚠️ "Dashboard failed to start"
- Проверьте что порт 8080 свободен
- Проверьте логи в `logs/taskpay_orchestrator.log`

## Дополнительная информация

- 📖 [Полная документация](docs/V6_FEATURES.md)
- 🔧 [Production Setup](docs/PRODUCTION_GUIDE.md)
- 🐛 [Troubleshooting](docs/TROUBLESHOOTING.md)
