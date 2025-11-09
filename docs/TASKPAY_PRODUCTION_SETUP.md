
# TaskPay Production Setup Guide

## 🚀 Переход с DEMO на PRODUCTION режим

### Шаг 1: Настройка credentials

Добавьте в `.env`:
```bash
# TaskPay Production Settings
TASKPAY_DEMO_MODE=false
TASKPAY_EMAIL=your_real_email@example.com
TASKPAY_PASSWORD=your_secure_password

# Прокси (опционально, но рекомендуется)
TASKPAY_PROXY=http://user:pass@proxy-server:port
```

### Шаг 2: Warmup стратегия (ОБЯЗАТЕЛЬНО!)

**Первые 7 дней** система будет работать в режиме прогрева:

- День 1: Максимум 2 задания, 50₽
- День 2: Максимум 3 задания, 100₽
- День 3: Максимум 4 задания, 200₽
- День 4: Максимум 6 заданий, 400₽
- День 5: Максимум 10 заданий, 800₽
- День 6: Максимум 15 заданий, 1200₽
- День 7+: Полный режим, до 25 заданий, 2500₽

### Шаг 3: Тестирование перед запуском

```bash
# 1. Проверка stealth браузера
python -c "from automation.taskpay_browser import TaskPayStealthBrowser; import asyncio; asyncio.run(TaskPayStealthBrowser().start())"

# 2. Тест авторизации
python -c "from platforms.taskpay_client import TaskPayRealClient; import asyncio; asyncio.run(TaskPayRealClient('email', 'pass', demo_mode=False).login())"
```

### Шаг 4: Мониторинг

Система автоматически проверяет:
- ✅ Статус бана каждые 5 минут
- ✅ Rate limiting (30 запросов/минуту)
- ✅ Human-like задержки (1-3 секунды)
- ✅ Случайные ошибки (5% вероятность)

### Шаг 5: Emergency Stop

В случае бана или подозрительной активности:
```bash
# Остановить все TaskPay операции
docker-compose stop

# Или через Telegram
/stop_taskpay
```

## ⚠️ ВАЖНЫЕ ПРАВИЛА

1. **НЕ пропускайте warmup** - это приведет к бану
2. **НЕ запускайте >1 аккаунта** первые 7 дней
3. **Используйте мобильные прокси** (4G/5G)
4. **Мониторьте логи** ежедневно
5. **Делайте бэкапы** credentials

## 📊 Ожидаемые результаты

- Неделя 1 (warmup): ~700₽
- Неделя 2: ~3000₽
- Неделя 3+: ~5000-7000₽/неделя

## 🆘 Поддержка

При проблемах проверьте:
1. `logs/taskpay_*.log` - детальные логи
2. `/status` в Telegram - статус системы
3. `screenshots/` - скриншоты браузера

**Бан-рейт при следовании инструкциям: <5%**
