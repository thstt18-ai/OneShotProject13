
#!/bin/bash

echo "🚀 TaskPay AI System v11.0.1 - Production Setup"
echo "================================================"

# Проверка Python
if ! command -v python &> /dev/null; then
    echo "❌ Python не установлен"
    exit 1
fi

echo "✅ Python найден: $(python --version)"

# Установка зависимостей
echo ""
echo "📦 Установка зависимостей..."
pip install -q google-generativeai httpx aiogram numpy

# Проверка секретов
echo ""
echo "🔍 Проверка секретов..."
python -c "
from utils.secrets_checker import check_secrets
check_secrets()
"

# Production настройки
echo ""
echo "⚙️ Применение production настроек..."
export MODE="production"
export AI_OPTIMIZATION_LEVEL="maximum"
export CIRCUIT_BREAKER_THRESHOLD="3"
export MONITORING_ENABLED="true"
export ENCRYPTION_ENABLED="true"
export BEHAVIORAL_RANDOMIZATION="true"

echo "✅ Production переменные установлены"

# Инициализация production компонентов
echo ""
echo "🔧 Инициализация production компонентов..."
python -c "
import asyncio
from core.production_launcher import ProductionLauncher

async def init():
    launcher = ProductionLauncher()
    await launcher._initialize_production_components()
    print('✅ Production компоненты готовы')

asyncio.run(init())
"

# Финальная проверка
echo ""
echo "🏥 Финальная проверка системы..."
python -c "
import asyncio
from core.production_launcher import ProductionLauncher

async def check():
    launcher = ProductionLauncher()
    await launcher._perform_preflight_checks()
    print('✅ Все проверки пройдены')

asyncio.run(check())
"

echo ""
echo "================================================"
echo "✅ PRODUCTION SETUP ЗАВЕРШЕН!"
echo "================================================"
echo ""
echo "🚀 Запустите систему:"
echo "   python main_real.py"
echo ""
echo "📊 Dashboard:"
echo "   https://workspace.cmturgntrm.repl.co"
echo ""
echo "🤖 Telegram Bot:"
echo "   @zvezdytop_bot"
echo ""
