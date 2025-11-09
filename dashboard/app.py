
"""
TaskPay Web Dashboard v7.1 - Simplified & Working
FastAPI + Real-time stats
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, Any
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

import sys
sys.path.append(str(Path(__file__).parent.parent))

from core.shared_state import get_shared_state

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI App
app = FastAPI(title="TaskPay Dashboard v7.1")

# CORS with Telegram WebApp support
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"]
)

# Request logging middleware
@app.middleware("http")
async def log_requests(request, call_next):
    logger.info(f"📨 {request.method} {request.url.path}")
    try:
        response = await call_next(request)
        logger.info(f"✅ Response: {response.status_code}")
        return response
    except Exception as e:
        logger.error(f"❌ Request error: {e}")
        raise

# Global references
orchestrator = None
shared_state = get_shared_state()


def init_dashboard(orch):
    """Initialize dashboard with orchestrator"""
    global orchestrator
    orchestrator = orch
    logger.info("✅ Dashboard initialized with orchestrator")


@app.get("/")
async def root():
    """Main dashboard page"""
    html = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
    <title>TaskPay Dashboard v7.1</title>
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        .header {
            background: rgba(255,255,255,0.1);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 25px;
            color: white;
            text-align: center;
        }
        .header h1 {
            font-size: 2em;
            margin-bottom: 10px;
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 25px;
        }
        .stat-card {
            background: rgba(255,255,255,0.95);
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.1);
            transition: transform 0.3s;
        }
        .stat-card:hover {
            transform: translateY(-5px);
        }
        .stat-label {
            font-size: 0.9em;
            color: #666;
            margin-bottom: 10px;
        }
        .stat-value {
            font-size: 2.5em;
            font-weight: bold;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .status-indicator {
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
        }
        .status-online { background: #10b981; }
        .status-offline { background: #ef4444; }
        .info-section {
            background: rgba(255,255,255,0.95);
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 25px;
        }
        .info-section h2 {
            margin-bottom: 15px;
            color: #667eea;
        }
        .info-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
        }
        .info-item {
            padding: 15px;
            background: #f9fafb;
            border-radius: 10px;
            border-left: 4px solid #667eea;
        }
        .update-time {
            text-align: center;
            color: rgba(255,255,255,0.8);
            margin-top: 15px;
            font-size: 0.9em;
        }
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        .loading {
            animation: pulse 2s infinite;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 TaskPay Dashboard v7.1</h1>
            <p>Система автоматического заработка</p>
            <div class="update-time" id="updateTime">Загрузка...</div>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-label">💰 Заработано</div>
                <div class="stat-value" id="balance">0₽</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">✅ Заданий выполнено</div>
                <div class="stat-value" id="tasks">0</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">👷 Активных воркеров</div>
                <div class="stat-value" id="workers">0</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">
                    <span class="status-indicator" id="statusDot"></span>
                    Статус системы
                </div>
                <div class="stat-value" id="status" style="font-size:1.5em;">—</div>
            </div>
        </div>

        <div class="info-section">
            <h2>📊 Информация о системе</h2>
            <div class="info-grid">
                <div class="info-item">
                    <strong>Режим работы</strong>
                    <div id="mode">—</div>
                </div>
                <div class="info-item">
                    <strong>Последнее обновление</strong>
                    <div id="lastUpdate">—</div>
                </div>
                <div class="info-item">
                    <strong>Средний доход/задание</strong>
                    <div id="avgEarnings">—</div>
                </div>
                <div class="info-item">
                    <strong>Блокировки</strong>
                    <div id="bans">Нет</div>
                </div>
            </div>
        </div>
    </div>

    <script>
        // Initialize Telegram WebApp
        let tg = window.Telegram?.WebApp;
        if (tg) {
            tg.ready();
            tg.expand();
            console.log('✅ Telegram WebApp initialized');
        }

        async function updateStats() {
            try {
                const response = await fetch('/api/stats');
                const data = await response.json();
                
                // Update stats
                document.getElementById('balance').textContent = data.balance.toFixed(2) + '₽';
                document.getElementById('tasks').textContent = data.tasks;
                document.getElementById('workers').textContent = data.workers;
                document.getElementById('status').textContent = data.status === 'online' ? 'Работает' : 'Остановлена';
                
                // Update status indicator
                const statusDot = document.getElementById('statusDot');
                statusDot.className = 'status-indicator ' + 
                    (data.status === 'online' ? 'status-online' : 'status-offline');
                
                // Update info
                document.getElementById('mode').textContent = data.demo_mode ? 'DEMO' : 'PRODUCTION';
                document.getElementById('lastUpdate').textContent = new Date(data.timestamp).toLocaleTimeString('ru-RU');
                
                const avgEarnings = data.tasks > 0 ? (data.balance / data.tasks).toFixed(2) : '0.00';
                document.getElementById('avgEarnings').textContent = avgEarnings + '₽';
                
                document.getElementById('bans').textContent = data.ban_detected ? '⚠️ Обнаружен' : '✅ Нет';
                
                // Update time
                document.getElementById('updateTime').textContent = 
                    'Обновлено: ' + new Date().toLocaleTimeString('ru-RU');
                
            } catch (error) {
                console.error('Ошибка обновления:', error);
                document.getElementById('status').textContent = 'Ошибка';
            }
        }
        
        // Initial update
        updateStats();
        
        // Update every 3 seconds
        setInterval(updateStats, 3000);
    </script>
</body>
</html>
    """
    return HTMLResponse(html)


@app.get("/api/stats")
async def get_stats():
    """Get current statistics"""
    try:
        state = await shared_state.get()
        
        # Get data from orchestrator if available
        if orchestrator and hasattr(orchestrator, 'worker_pool'):
            try:
                stats = orchestrator.worker_pool.get_stats()
                balance = stats.get("total_earnings", 0.0)
                tasks = stats.get("total_tasks_completed", 0)
                workers = stats.get("active_workers", 0)
            except Exception as e:
                logger.error(f"Error getting orchestrator stats: {e}")
                balance = state.get("balance", 0.0)
                tasks = state.get("tasks_completed", 0)
                workers = state.get("active_workers", 0)
        else:
            balance = state.get("balance", 0.0)
            tasks = state.get("tasks_completed", 0)
            workers = state.get("active_workers", 0)
        
        return JSONResponse({
            "balance": float(balance),
            "tasks": int(tasks),
            "workers": int(workers),
            "timestamp": datetime.now().isoformat(),
            "status": "online" if orchestrator and getattr(orchestrator, 'is_running', False) else "offline",
            "ban_detected": state.get("ban_detected", False),
            "demo_mode": getattr(orchestrator, 'demo_mode', True) if orchestrator else True
        })
        
    except Exception as e:
        logger.error(f"Error in /api/stats: {e}", exc_info=True)
        return JSONResponse({
            "balance": 0.0,
            "tasks": 0,
            "workers": 0,
            "timestamp": datetime.now().isoformat(),
            "status": "error",
            "ban_detected": False,
            "demo_mode": True,
            "error": str(e)
        }, status_code=500)


@app.get("/health")
async def health():
    """Health check"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "orchestrator": "connected" if orchestrator else "disconnected"
    }


def run_dashboard(host: str = "0.0.0.0", port: int = 8080):
    """Run dashboard"""
    logger.info(f"🌐 Starting TaskPay Dashboard on {host}:{port}...")
    try:
        # Kill existing process on port
        import subprocess
        try:
            subprocess.run(['fuser', '-k', f'{port}/tcp'], stderr=subprocess.DEVNULL, timeout=2)
        except:
            pass
        
        # Run server
        uvicorn.run(
            app,
            host=host,
            port=port,
            log_level="warning",
            access_log=False
        )
    except Exception as e:
        logger.error(f"❌ Dashboard error: {e}", exc_info=True)


if __name__ == "__main__":
    run_dashboard()
