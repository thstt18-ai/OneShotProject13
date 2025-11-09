"""
Environment Loader - Auto-detection of Replit/Server Environment
"""
import os
import secrets
import logging

logger = logging.getLogger(__name__)


def load_repl_config():
    """Auto-detection and configuration of environment"""
    
    # Check if running on Replit
    if "REPLIT_DB_URL" in os.environ:
        # We're on Replit
        repl_slug = os.environ.get("REPL_SLUG", "taskpay")
        repl_owner = os.environ.get("REPL_OWNER", "user")
        replit_cluster = os.environ.get("REPLIT_CLUSTER", "replit.dev")
        
        os.environ["REPL_URL"] = f"https://{repl_slug}-{repl_owner}.{replit_cluster}"
        
        # Use Replit's secure key if available, otherwise generate
        if not os.environ.get("MASTER_KEY"):
            os.environ["MASTER_KEY"] = os.environ.get("REPL_ID", secrets.token_urlsafe(32))
        
        logger.info(f"🔧 Replit detected: {os.environ['REPL_URL']}")
        logger.info(f"🔑 Master key configured")
        
    else:
        # Server environment
        os.environ.setdefault("REPL_URL", "http://localhost:5000")
        
        if not os.environ.get("MASTER_KEY"):
            # Generate master key
            master_key = secrets.token_urlsafe(32)
            os.environ["MASTER_KEY"] = master_key
            logger.warning(f"⚠️ Generated temporary MASTER_KEY: {master_key}")
            logger.warning("⚠️ Set MASTER_KEY in .env for production!")
        
        logger.info(f"🔧 Server environment: {os.environ['REPL_URL']}")
    
    # Auto-detect demo mode
    if not os.environ.get("DEMO_MODE"):
        # If no TaskPay credentials, enable demo mode
        if not os.environ.get("TASKPAY_ACCOUNTS"):
            os.environ["DEMO_MODE"] = "true"
            logger.warning("⚠️ No TASKPAY_ACCOUNTS found, enabling DEMO_MODE")
        else:
            os.environ["DEMO_MODE"] = "false"
    
    # Set defaults
    os.environ.setdefault("REDIS_URL", "redis://localhost:6379")
    os.environ.setdefault("WARMUP_MODE", "true")
    os.environ.setdefault("MAX_EARNINGS_PER_DAY", "50")
    
    logger.info("✅ Environment configuration loaded successfully")
    
    return {
        "repl_url": os.environ.get("REPL_URL"),
        "master_key": os.environ.get("MASTER_KEY"),
        "demo_mode": os.environ.get("DEMO_MODE") == "true",
        "redis_url": os.environ.get("REDIS_URL"),
    }


def get_proxies_from_file(region: str = 'all'):
    """Загрузить прокси из config/proxies.txt"""
    proxies = []
    
    try:
        with open('config/proxies.txt', 'r') as f:
            current_region = None
            for line in f:
                line = line.strip()
                
                # Определяем регион по комментарию
                if 'PROXY_MOSCOW' in line:
                    current_region = 'moscow'
                    continue
                elif 'PROXY_SPB' in line:
                    current_region = 'spb'
                    continue
                
                # Пропускаем комментарии и пустые строки
                if not line or line.startswith('#'):
                    continue
                
                # Добавляем прокси в зависимости от региона
                if region == 'all' or region == current_region:
                    proxies.append(f'http://{line}')
        
        logger.info(f"✅ Загружено {len(proxies)} прокси из файла (регион: {region})")
    except Exception as e:
        logger.warning(f"⚠️ Не удалось загрузить прокси из файла: {e}")
    
    return proxies


def get_taskpay_accounts():
    """Parse and return TaskPay accounts from environment"""
    import json
    
    accounts_str = os.environ.get("TASKPAY_ACCOUNTS", "[]")
    
    if not accounts_str or accounts_str == "[]":
        logger.warning("⚠️ TASKPAY_ACCOUNTS не настроен или пустой")
        logger.info("💡 Добавьте в Secrets:")
        logger.info('   TASKPAY_ACCOUNTS=[{"email":"your@email.com","password":"your_password"}]')
        return []
    
    try:
        accounts = json.loads(accounts_str)
        logger.info(f"✅ Загружено {len(accounts)} TaskPay аккаунтов")
        
        # Валидация аккаунтов
        valid_accounts = []
        for i, acc in enumerate(accounts):
            if not acc.get("email") or not acc.get("password"):
                logger.error(f"❌ Аккаунт #{i+1} невалиден (нет email или password)")
                continue
            logger.info(f"   ✓ Аккаунт {i+1}: {acc['email'][:3]}***@{acc['email'].split('@')[1] if '@' in acc['email'] else '***'}")
            valid_accounts.append(acc)
        
        return valid_accounts
    except json.JSONDecodeError as e:
        logger.error(f"❌ Ошибка парсинга TASKPAY_ACCOUNTS: {e}")
        logger.error(f"   Строка: {accounts_str[:100]}...")
        return []


def get_proxies():
    """Получить прокси из переменных окружения или из файла по умолчанию"""
    proxies = []
    
    # Проверяем переменные окружения
    proxy_moscow = os.environ.get('PROXY_MOSCOW', '').strip()
    proxy_spb = os.environ.get('PROXY_SPB', '').strip()
    
    if proxy_moscow:
        moscow_proxies = [p.strip() for p in proxy_moscow.split(',') if p.strip()]
        proxies.extend(moscow_proxies)
        logger.info(f"✅ Загружено {len(moscow_proxies)} прокси Москвы из окружения")
    else:
        # Загружаем из файла
        moscow_proxies = get_proxies_from_file('moscow')
        proxies.extend(moscow_proxies)
        if moscow_proxies:
            logger.info(f"✅ Использованы {len(moscow_proxies)} прокси Москвы по умолчанию")
    
    if proxy_spb:
        spb_proxies = [p.strip() for p in proxy_spb.split(',') if p.strip()]
        proxies.extend(spb_proxies)
        logger.info(f"✅ Загружено {len(spb_proxies)} прокси СПб из окружения")
    else:
        # Загружаем из файла
        spb_proxies = get_proxies_from_file('spb')
        proxies.extend(spb_proxies)
        if spb_proxies:
            logger.info(f"✅ Использованы {len(spb_proxies)} прокси СПб по умолчанию")
    
    # Если прокси не найдены, система автоматически запустит поиск через ProxyManager
    if not proxies:
        logger.warning("⚠️ Прокси не найдены, ProxyManager запустит автопоиск")
    
    return proxies
