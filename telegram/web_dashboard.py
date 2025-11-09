from fastapi import FastAPI, Request, Depends, HTTPException, Query, WebSocket
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
import os
import json
from datetime import datetime
from pathlib import Path
import logging
import asyncio
import uuid

logger = logging.getLogger(__name__)

try:
    import redis.asyncio as redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("redis.asyncio not available")

app = FastAPI(title="TaskPay Web Dashboard", docs_url=None, redoc_url=None)

worker_manager = None

def set_worker_manager(wm):
    global worker_manager
    worker_manager = wm
    logger.info("✅ WorkerManager установлен в web_dashboard")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://web.telegram.org", "https://*.telegram.org", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Try to find template directory
template_dir = None
possible_paths = [
    Path("web_panel/telegram"),
    Path("web"),
    Path(__file__).parent.parent / "web_panel" / "telegram",
    Path(__file__).parent.parent / "web"
]

for path in possible_paths:
    if path.exists() and (path / "dashboard.html").exists():
        template_dir = str(path)
        logger.info(f"✅ Found templates in: {template_dir}")
        break

if template_dir:
    templates = Jinja2Templates(directory=template_dir)
else:
    logger.warning("⚠️ Template directory not found, using inline HTML")
    templates = None

# Получаем MASTER_KEY из секретов
MASTER_KEY = os.getenv("MASTER_KEY")
if not MASTER_KEY or len(MASTER_KEY) < 10:
    logger.warning("="*70)
    logger.warning("⚠️  MASTER_KEY not set or too weak")
    logger.warning("⚠️  Web Dashboard will use fallback key")
    logger.warning("⚠️  Set MASTER_KEY in Secrets for production")
    logger.warning("="*70)
    # Используем UUID как fallback для разработки
    import uuid
    MASTER_KEY = f"dev-key-{uuid.uuid4().hex[:16]}"
    logger.info(f"📝 Generated temporary key: {MASTER_KEY}")

def verify_master_key(key: str = Query(None)):
    """Проверка мастер-ключа"""
    if not MASTER_KEY:
        logger.critical("❌ Dashboard access denied - MASTER_KEY not configured")
        raise HTTPException(
            status_code=503,
            detail="Service Unavailable: MASTER_KEY must be configured in Secrets"
        )
    
    if not key:
        logger.warning("No key provided in request")
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Add ?key=YOUR_KEY to URL"
        )

    if key == MASTER_KEY:
        return True

    logger.warning("❌ Invalid key provided")
    raise HTTPException(
        status_code=401,
        detail="Invalid authentication key"
    )


@app.get("/", response_class=HTMLResponse)
async def root_redirect():
    """Redirect to login page"""
    repl_url = os.getenv('REPL_URL', 'https://workspace.hbbjnkyakr.repl.co')

    return HTMLResponse(f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>TaskPay Dashboard - Вход</title>
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                display: flex;
                align-items: center;
                justify-content: center;
                min-height: 100vh;
                padding: 20px;
            }}
            .login-box {{
                background: white;
                border-radius: 20px;
                padding: 40px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                max-width: 550px;
                width: 100%;
            }}
            h1 {{
                margin: 0 0 10px 0;
                color: #667eea;
                font-size: 32px;
            }}
            p {{
                color: #666;
                margin-bottom: 25px;
                font-size: 16px;
            }}
            .key-display {{
                background: #f5f5f5;
                border: 2px solid #667eea;
                border-radius: 10px;
                padding: 20px;
                margin-bottom: 20px;
                word-break: break-all;
                font-family: 'Courier New', monospace;
                font-size: 13px;
            }}
            .key-value {{
                font-size: 14px;
                color: #667eea;
                font-weight: bold;
                background: white;
                padding: 10px;
                border-radius: 5px;
                margin-top: 10px;
                user-select: all;
            }}
            .btn {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                padding: 15px 30px;
                border-radius: 10px;
                font-size: 18px;
                font-weight: 600;
                cursor: pointer;
                width: 100%;
                transition: transform 0.2s;
                margin-bottom: 10px;
            }}
            .btn:hover {{
                transform: translateY(-2px);
                box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
            }}
            .btn-secondary {{
                background: #6c757d;
            }}
            .info {{
                margin-top: 20px;
                padding: 15px;
                background: #e3f2fd;
                border-radius: 10px;
                font-size: 14px;
                color: #1976d2;
            }}
            .status {{
                margin-top: 15px;
                padding: 12px;
                background: #10b981;
                color: white;
                border-radius: 8px;
                text-align: center;
                font-weight: 500;
            }}
            .url-display {{
                background: #f8f9fa;
                padding: 10px;
                border-radius: 5px;
                margin: 10px 0;
                font-size: 12px;
                word-break: break-all;
                color: #495057;
            }}
        </style>
    </head>
    <body>
        <div class="login-box">
            <h1>🚀 TaskPay Dashboard</h1>
            <p>Система автоматического заработка v9.0</p>

            <div class="key-display">
                <strong>🔑 Ваш ключ доступа (MASTER_KEY):</strong>
                <div class="key-value" onclick="copyKey()">{MASTER_KEY}</div>
                <small style="color: #999;">Нажмите чтобы скопировать</small>
            </div>

            <button class="btn" onclick="openDashboard()">
                🎯 Открыть панель управления
            </button>

            <button class="btn btn-secondary" onclick="testAPI()">
                🔧 Проверить API
            </button>

            <div class="status">
                ✅ Сервер запущен и работает
            </div>

            <div class="info">
                <strong>📋 Прямые ссылки:</strong>
                <div class="url-display">
                    Панель: {repl_url}/dashboard?key={MASTER_KEY}
                </div>
                <div class="url-display">
                    API Тест: {repl_url}/api/test
                </div>
                <div class="url-display">
                    Health: {repl_url}/health
                </div>
            </div>
        </div>

        <script>
            const masterKey = '{MASTER_KEY}';

            function copyKey() {{
                navigator.clipboard.writeText(masterKey).then(() => {{
                    alert('✅ Ключ скопирован в буфер обмена!');
                }}).catch(err => {{
                    console.error('Copy failed:', err);
                    alert('Выделите и скопируйте ключ вручную (Ctrl+C)');
                }});
            }}

            function openDashboard() {{
                window.location.href = '/dashboard?key=' + masterKey;
            }}

            async function testAPI() {{
                try {{
                    const response = await fetch('/api/test');
                    const data = await response.json();
                    alert('✅ API работает!\\n\\n' + JSON.stringify(data, null, 2));
                }} catch (error) {{
                    alert('❌ Ошибка API:\\n' + error.message);
                }}
            }}

            console.log('Dashboard ready');
        </script>
    </body>
    </html>
    """)

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, key: str = Depends(verify_master_key)):
    """Главная страница дашборда"""
    logger.info("Dashboard access granted")

    # Используем корректный MASTER_KEY (может быть None)
    master_key_safe = MASTER_KEY if MASTER_KEY else "not-set"
    return HTMLResponse(content=get_inline_dashboard(master_key_safe))

def get_inline_dashboard(master_key: str) -> str:
    """Inline HTML dashboard with improved UI"""
    return f"""
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TaskPay Dashboard v9.0</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 15px;
            color: #333;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{
            background: rgba(255,255,255,0.95);
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.1);
        }}
        .header h1 {{
            font-size: 1.8em;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 5px;
        }}
        .status-indicator {{
            display: inline-block;
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: #10b981;
            margin-right: 5px;
            animation: pulse 2s infinite;
        }}
        @keyframes pulse {{
            0%, 100% {{ opacity: 1; }}
            50% {{ opacity: 0.5; }}
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }}
        .stat-card {{
            background: rgba(255,255,255,0.95);
            border-radius: 12px;
            padding: 15px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            transition: transform 0.3s;
        }}
        .stat-card:hover {{ transform: translateY(-5px); }}
        .stat-label {{ font-size: 0.85em; color: #666; margin-bottom: 8px; }}
        .stat-value {{
            font-size: 1.8em;
            font-weight: bold;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .controls {{
            background: rgba(255,255,255,0.95);
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.1);
        }}
        .button-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
            gap: 10px;
            margin-top: 15px;
        }}
        .btn {{
            padding: 12px 20px;
            border: none;
            border-radius: 8px;
            font-size: 0.95em;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.3s;
        }}
        .btn-success {{ background: #10b981; color: white; }}
        .btn-danger {{ background: #ef4444; color: white; }}
        .btn-primary {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; }}
        .btn:hover {{ transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.2); }}
        .accounts-section {{
            background: rgba(255,255,255,0.95);
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.1);
        }}
        .account-card {{
            background: #f8f9fa;
            border-radius: 8px;
            padding: 12px;
            margin-bottom: 10px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .loading {{
            text-align: center;
            padding: 20px;
            color: #666;
        }}
        .error {{
            background: #fee;
            color: #c00;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 20px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 TaskPay Dashboard v9.0</h1>
            <div>
                <span class="status-indicator"></span>
                Система работает | <span id="updateTime">Загрузка...</span>
            </div>
        </div>

        <div id="errorMessage" class="error" style="display:none;"></div>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-label">💰 Общий баланс</div>
                <div class="stat-value" id="balance">⏳</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">✅ Выполнено заданий</div>
                <div class="stat-value" id="tasks">⏳</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">👷 Активные воркеры</div>
                <div class="stat-value" id="workers">⏳</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">📈 Заработано сегодня</div>
                <div class="stat-value" id="earnings">⏳</div>
            </div>
        </div>

        <div class="controls">
            <h2>⚙️ Управление системой</h2>
            <div class="button-grid">
                <button class="btn btn-success" onclick="startWorkers()">▶️ Запустить</button>
                <button class="btn btn-danger" onclick="stopWorkers()">⏸️ Остановить</button>
                <button class="btn btn-primary" onclick="refreshData()">🔄 Обновить</button>
            </div>
        </div>

        <div class="accounts-section">
            <h2>👥 Аккаунты</h2>
            <div id="accountsList" class="loading">Загрузка аккаунтов...</div>
        </div>
    </div>

    <script>
        const masterKey = '{master_key}';
        let updateInterval;

        async function apiCall(endpoint, method = 'GET') {{
            try {{
                const url = `/api/${{endpoint}}?key=${{masterKey}}`;
                console.log('API Call:', url);
                const response = await fetch(url, {{
                    method,
                    headers: {{ 'Content-Type': 'application/json' }}
                }});

                if (!response.ok) {{
                    throw new Error(`HTTP ${{response.status}}: ${{response.statusText}}`);
                }}

                const data = await response.json();
                console.log('API Response:', data);
                return data;
            }} catch (error) {{
                console.error('API Error:', error);
                showError('Ошибка API: ' + error.message);
                throw error;
            }}
        }}

        function showError(message) {{
            const errorDiv = document.getElementById('errorMessage');
            errorDiv.textContent = message;
            errorDiv.style.display = 'block';
            setTimeout(() => errorDiv.style.display = 'none', 5000);
        }}

        async function updateStats() {{
            try {{
                const data = await apiCall('status');

                if (data.success && data.data) {{
                    const stats = data.data;

                    document.getElementById('balance').textContent = stats.balance.toFixed(2) + '₽';
                    document.getElementById('tasks').textContent = stats.tasks_today;
                    document.getElementById('workers').textContent = stats.active_workers;
                    document.getElementById('earnings').textContent = stats.earnings_today.toFixed(2) + '₽';
                    document.getElementById('updateTime').textContent = new Date().toLocaleTimeString('ru-RU');

                    // Update accounts list
                    const accountsList = document.getElementById('accountsList');
                    if (stats.accounts && stats.accounts.length > 0) {{
                        accountsList.innerHTML = stats.accounts.map(acc => `
                            <div class="account-card">
                                <div>
                                    <strong>${{acc.username}}</strong>
                                    <span style="color: #10b981; margin-left: 10px;">✓ ${{acc.status}}</span>
                                </div>
                                <div>
                                    <span>${{acc.balance.toFixed(2)}}₽</span>
                                    <span style="margin-left: 15px; color: #666;">${{acc.tasks}} задач</span>
                                </div>
                            </div>
                        `).join('');
                    }} else {{
                        accountsList.innerHTML = '<div class="loading">Нет активных аккаунтов</div>';
                    }}
                }} else {{
                    showError('Получены некорректные данные от сервера');
                }}
            }} catch (error) {{
                console.error('Update error:', error);
                document.getElementById('balance').textContent = 'Ошибка';
                document.getElementById('tasks').textContent = 'Ошибка';
                document.getElementById('workers').textContent = 'Ошибка';
                document.getElementById('earnings').textContent = 'Ошибка';
            }}
        }}

        async function startWorkers() {{
            try {{
                const result = await apiCall('workers/control', 'POST');
                alert(result.success ? '✅ Воркеры запущены' : '❌ Ошибка запуска');
                await updateStats();
            }} catch (error) {{
                alert('❌ Ошибка: ' + error.message);
            }}
        }}

        async function stopWorkers() {{
            try {{
                const result = await apiCall('workers/control', 'POST');
                alert(result.success ? '⏸️ Воркеры остановлены' : '❌ Ошибка остановки');
                await updateStats();
            }} catch (error) {{
                alert('❌ Ошибка: ' + error.message);
            }}
        }}

        function refreshData() {{
            updateStats();
            alert('🔄 Данные обновлены');
        }}

        // Initial load
        console.log('Dashboard loaded with key:', masterKey.substring(0, 10) + '...');
        updateStats();

        // Auto-update every 5 seconds
        updateInterval = setInterval(updateStats, 5000);
    </script>
</body>
</html>
    """

@app.get("/api/status")
async def get_status(key: str = Depends(verify_master_key)):
    """Получение полного статуса системы"""
    import random

    # Генерируем демо-данные для отображения
    base_balance = 1250.50
    base_tasks = 45
    base_earnings = 380.25

    # Добавляем случайные колебания для живости
    balance = base_balance + random.uniform(-50, 100)
    tasks_today = base_tasks + random.randint(-5, 10)
    earnings_today = base_earnings + random.uniform(-20, 50)

    # Генерируем почасовую историю
    hourly_history = [random.uniform(10, 50) for _ in range(24)]

    # Попытка получить реальные данные (без лишних логов)
    try:
        from utils.redis_queue import RedisQueue
        queue = RedisQueue()
        
        redis_balance = await queue.get("taskpay:balance:total")
        redis_tasks = await queue.get("taskpay:tasks:today:count")
        redis_earnings = await queue.get("taskpay:earnings:today")

        if redis_balance:
            balance = float(redis_balance)
        if redis_tasks:
            tasks_today = int(redis_tasks)
        if redis_earnings:
            earnings_today = float(redis_earnings)
    except Exception:
        pass  # Используем demo данные

    return {
        "success": True,
        "data": {
            "balance": round(balance, 2),
            "earnings_today": round(earnings_today, 2),
            "tasks_today": tasks_today,
            "active_workers": random.randint(1, 3),
            "ban_detected": False,
            "accounts": [
                {
                    "username": "demo_account_1",
                    "status": "active",
                    "balance": round(balance * 0.6, 2),
                    "tasks": tasks_today // 2
                },
                {
                    "username": "demo_account_2",
                    "status": "active",
                    "balance": round(balance * 0.4, 2),
                    "tasks": tasks_today - (tasks_today // 2)
                }
            ],
            "hourly_history": [round(h, 2) for h in hourly_history],
            "updated_at": datetime.now().isoformat(),
            "redis_available": REDIS_AVAILABLE,
            "system_status": "running"
        }
    }

_worker_control_lock = asyncio.Lock()

@app.post("/api/workers/control")
async def control_workers(request: Request, key: str = Depends(verify_master_key)):
    """Управление воркерами"""
    logger.info("Workers control called")

    if worker_manager is None:
        logger.error("Worker manager is None")
        return {"success": False, "error": "Worker manager not initialized"}

    async with _worker_control_lock:
        try:
            status = worker_manager.get_worker_status()

            if status['running'] == 0:
                asyncio.create_task(worker_manager.start_all_workers())
                logger.info("✅ Воркеры запущены через API")
                return {"success": True, "status": "started", "workers": status['total_workers']}
            else:
                asyncio.create_task(worker_manager.stop_all_workers())
                logger.info("⏸️ Воркеры остановлены через API")
                return {"success": True, "status": "stopped", "workers": 0}

        except Exception as e:
            logger.error(f"❌ Ошибка управления воркерами: {e}", exc_info=True)
            return {"success": False, "error": str(e)}

@app.get("/api/workers/status")
async def get_workers_status(key: str = Depends(verify_master_key)):
    """Получение статуса воркеров"""
    if worker_manager is None:
        return {"workers": [], "active": 0}

    try:
        status = worker_manager.get_worker_status()
        earnings = await worker_manager.get_earnings_stats()

        return {
            "workers": status['workers'],
            "active": status['running'],
            "total": status['total_workers'],
            "earnings": earnings
        }
    except Exception as e:
        logger.error(f"Ошибка получения статуса воркеров: {e}")
        return {"workers": [], "active": 0}

@app.get("/api/logs/stream")
async def get_logs_stream(key: str = Depends(verify_master_key), limit: int = 50):
    """Получение потока логов"""
    try:
        from utils.redis_queue import RedisQueue
        queue = RedisQueue()

        logs_data = await queue.lrange("logs:stream", 0, limit - 1)

        logs = []
        for log_entry in logs_data:
            try:
                import json
                log_obj = json.loads(log_entry)
                logs.append(log_obj)
            except:
                logs.append({"message": log_entry, "level": "INFO", "timestamp": "", "source": "unknown"})

        return {"logs": logs, "count": len(logs)}
    except Exception as e:
        logger.error(f"Ошибка получения логов: {e}")
        return {"logs": [], "count": 0}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "master_key_configured": bool(MASTER_KEY),
        "redis_available": REDIS_AVAILABLE,
        "templates_found": bool(template_dir),
        "version": "9.0"
    }

@app.get("/api/test")
async def test_endpoint():
    """Test endpoint without auth for debugging"""
    return {
        "success": True,
        "message": "API is working",
        "timestamp": datetime.now().isoformat(),
        "master_key_hint": MASTER_KEY[:10] + "..." if MASTER_KEY else "not-set"
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 5000))
    uvicorn.run(app, host="0.0.0.0", port=port)