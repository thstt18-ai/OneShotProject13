
"""
Proxy Manager для IP-ротации с автономной системой проверки и автопоиска
Управление прокси-серверами для избежания блокировок
"""

import random
import logging
import asyncio
import aiohttp
import time
from typing import Optional, List, Dict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class ProxyManager:
    """Менеджер прокси-серверов с автономной системой проверки"""
    
    def __init__(self, proxies_file: str = 'config/proxies.txt'):
        self.proxies_file = proxies_file
        self.proxies = []
        self.current_proxy_index = 0
        self.proxy_stats = {}
        
        self.rotation_counter = 0
        self.tasks_per_rotation = 7
        
        # Настройки автопроверки
        self.auto_check_enabled = True
        self.check_interval = 300  # 5 минут
        self.check_timeout = 10  # таймаут проверки прокси
        self.last_check_time = None
        
        # Настройки автопоиска
        self.auto_search_enabled = True
        self.search_interval = 1800  # 30 минут
        self.last_search_time = None
        self.min_proxies_threshold = 5  # минимум рабочих прокси
        
        self._load_proxies()
        
        # Фоновые задачи запускаются через async start()
        self._checker_task = None
        self._searcher_task = None
        self._started = False
    
    async def start(self):
        """Запуск фоновых задач (должен вызываться после создания event loop)"""
        if self._started:
            return
        
        self._started = True
        logger.info("🚀 Starting ProxyManager background tasks...")
        
        if self.auto_check_enabled:
            self._checker_task = asyncio.create_task(self._background_checker())
            logger.info("✅ Proxy checker task started")
        
        if self.auto_search_enabled:
            self._searcher_task = asyncio.create_task(self._background_searcher())
            logger.info("✅ Proxy searcher task started")
    
    async def stop(self):
        """Остановка фоновых задач"""
        if self._checker_task:
            self._checker_task.cancel()
        if self._searcher_task:
            self._searcher_task.cancel()
        self._started = False
        logger.info("⏸️ ProxyManager stopped")
    
    def _load_proxies(self):
        """Загрузить список прокси из файла"""
        try:
            with open(self.proxies_file, 'r') as f:
                proxies_raw = []
                current_region = None
                
                for line in f:
                    line = line.strip()
                    
                    # Определяем регион
                    if 'PROXY_MOSCOW' in line:
                        current_region = 'moscow'
                        continue
                    elif 'PROXY_SPB' in line:
                        current_region = 'spb'
                        continue
                    
                    # Пропускаем комментарии и пустые строки
                    if not line or line.startswith('#'):
                        continue
                    
                    proxies_raw.append({
                        'line': line,
                        'region': current_region
                    })
                
            for proxy_data in proxies_raw:
                proxy = proxy_data['line']
                # Добавляем http:// если не указан протокол
                if not proxy.startswith(('http://', 'https://', 'socks4://', 'socks5://')):
                    proxy = f'http://{proxy}'
                
                self.proxies.append({
                    'address': proxy,
                    'type': self._detect_proxy_type(proxy),
                    'region': proxy_data['region'],
                    'failures': 0,
                    'successes': 0,
                    'last_used': None,
                    'last_checked': None,
                    'is_working': None,  # None = не проверен, True = работает, False = не работает
                    'response_time': None,
                    'auto_added': False  # добавлен автопоиском
                })
            
            if self.proxies:
                logger.info(f"✅ Загружено {len(self.proxies)} прокси из файла")
            else:
                logger.warning("⚠️ Прокси не загружены, работа без прокси")
                self._add_fallback_proxies()
                
        except FileNotFoundError:
            logger.warning(f"Файл {self.proxies_file} не найден, используются fallback прокси")
            self._add_fallback_proxies()
    
    async def _check_proxy(self, proxy: Dict) -> bool:
        """Проверить работоспособность прокси"""
        try:
            start_time = time.time()
            
            proxy_url = proxy['address']
            
            # Тестовые URL для проверки
            test_urls = [
                'http://httpbin.org/ip',
                'https://api.ipify.org?format=json',
                'http://ip-api.com/json'
            ]
            
            async with aiohttp.ClientSession() as session:
                for test_url in test_urls:
                    try:
                        async with session.get(
                            test_url,
                            proxy=proxy_url,
                            timeout=aiohttp.ClientTimeout(total=self.check_timeout)
                        ) as response:
                            if response.status == 200:
                                response_time = time.time() - start_time
                                proxy['response_time'] = round(response_time, 2)
                                proxy['is_working'] = True
                                proxy['last_checked'] = datetime.now()
                                logger.info(f"✅ Прокси {proxy['address']} работает ({response_time:.2f}s)")
                                return True
                    except Exception:
                        continue
            
            # Если все тесты провалились
            proxy['is_working'] = False
            proxy['last_checked'] = datetime.now()
            logger.warning(f"❌ Прокси {proxy['address']} не работает")
            return False
            
        except Exception as e:
            proxy['is_working'] = False
            proxy['last_checked'] = datetime.now()
            logger.error(f"❌ Ошибка проверки прокси {proxy['address']}: {e}")
            return False
    
    async def check_all_proxies(self):
        """Проверить все прокси асинхронно"""
        logger.info("🔍 Начинаем проверку всех прокси...")
        
        tasks = [self._check_proxy(proxy) for proxy in self.proxies]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        working_count = sum(1 for r in results if r is True)
        total_count = len(self.proxies)
        
        logger.info(f"✅ Проверка завершена: {working_count}/{total_count} рабочих прокси")
        
        # Сохраняем только рабочие прокси в файл
        await self._save_working_proxies()
        
        self.last_check_time = datetime.now()
        
        return {
            'total': total_count,
            'working': working_count,
            'failed': total_count - working_count
        }
    
    async def _save_working_proxies(self):
        """Сохранить только рабочие прокси в файл"""
        try:
            with open(self.proxies_file, 'w') as f:
                # Группируем по регионам
                moscow_proxies = [p for p in self.proxies if p.get('region') == 'moscow' and p.get('is_working')]
                spb_proxies = [p for p in self.proxies if p.get('region') == 'spb' and p.get('is_working')]
                other_proxies = [p for p in self.proxies if not p.get('region') and p.get('is_working')]
                
                # Сохраняем Москву
                if moscow_proxies:
                    f.write("\n# Прокси для Москвы (PROXY_MOSCOW)\n")
                    for proxy in moscow_proxies:
                        addr = proxy['address'].replace('http://', '').replace('https://', '')
                        f.write(f"{addr}\n")
                
                # Сохраняем СПб
                if spb_proxies:
                    f.write("\n# Прокси для СПб (PROXY_SPB)\n")
                    for proxy in spb_proxies:
                        addr = proxy['address'].replace('http://', '').replace('https://', '')
                        f.write(f"{addr}\n")
                
                # Сохраняем остальные
                if other_proxies:
                    f.write("\n# Другие прокси\n")
                    for proxy in other_proxies:
                        addr = proxy['address'].replace('http://', '').replace('https://', '')
                        f.write(f"{addr}\n")
            
            logger.info(f"💾 Сохранено {len(moscow_proxies) + len(spb_proxies) + len(other_proxies)} рабочих прокси")
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения прокси: {e}")
    
    async def _background_checker(self):
        """Фоновая задача автоматической проверки прокси"""
        await asyncio.sleep(30)  # Ждем 30 секунд после запуска
        
        while self.auto_check_enabled:
            try:
                logger.info("🔄 Запуск фоновой проверки прокси...")
                await self.check_all_proxies()
                
                # Удаляем нерабочие прокси
                self.proxies = [p for p in self.proxies if p.get('is_working')]
                
                # Проверяем, нужен ли автопоиск
                working_count = len(self.proxies)
                if working_count < self.min_proxies_threshold:
                    logger.warning(f"⚠️ Мало рабочих прокси ({working_count}), запускаем автопоиск...")
                    await self._search_new_proxies()
                
                await asyncio.sleep(self.check_interval)
                
            except Exception as e:
                logger.error(f"❌ Ошибка в фоновой проверке: {e}")
                await asyncio.sleep(60)
    
    async def _search_new_proxies(self):
        """Поиск новых рабочих прокси"""
        logger.info("🔍 Начинаем поиск новых прокси...")
        
        # Источники бесплатных прокси API
        sources = [
            'https://api.proxyscrape.com/v2/?request=get&protocol=http&timeout=10000&country=RU&ssl=all&anonymity=all',
            'https://www.proxy-list.download/api/v1/get?type=http&country=RU',
            'https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt',
            'https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt',
            'https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt',
        ]
        
        new_proxies_found = []
        
        try:
            async with aiohttp.ClientSession() as session:
                for source in sources:
                    try:
                        async with session.get(source, timeout=aiohttp.ClientTimeout(total=15)) as response:
                            if response.status == 200:
                                text = await response.text()
                                proxy_list = [line.strip() for line in text.split('\n') if line.strip()]
                                
                                # Фильтруем и проверяем новые прокси
                                for proxy_str in proxy_list[:20]:  # Берем первые 20 для проверки
                                    if ':' not in proxy_str:
                                        continue
                                    
                                    proxy_addr = f'http://{proxy_str}' if not proxy_str.startswith('http') else proxy_str
                                    
                                    # Проверяем, не добавлен ли уже
                                    if any(p['address'] == proxy_addr for p in self.proxies):
                                        continue
                                    
                                    # Создаем объект прокси
                                    new_proxy = {
                                        'address': proxy_addr,
                                        'type': self._detect_proxy_type(proxy_addr),
                                        'region': None,
                                        'failures': 0,
                                        'successes': 0,
                                        'last_used': None,
                                        'last_checked': None,
                                        'is_working': None,
                                        'response_time': None,
                                        'auto_added': True
                                    }
                                    
                                    # Проверяем работоспособность
                                    if await self._check_proxy(new_proxy):
                                        new_proxies_found.append(new_proxy)
                                        logger.info(f"✅ Найден новый рабочий прокси: {proxy_addr}")
                                        
                                        if len(new_proxies_found) >= 10:  # Ограничиваем 10 прокси за раз
                                            break
                    
                    except Exception as e:
                        logger.warning(f"⚠️ Ошибка получения прокси из {source}: {e}")
                        continue
                    
                    if len(new_proxies_found) >= 10:
                        break
        
        except Exception as e:
            logger.error(f"❌ Ошибка поиска прокси: {e}")
        
        # Добавляем найденные прокси
        if new_proxies_found:
            self.proxies.extend(new_proxies_found)
            await self._save_working_proxies()
            logger.info(f"✅ Добавлено {len(new_proxies_found)} новых рабочих прокси")
        else:
            logger.warning("⚠️ Новые рабочие прокси не найдены")
        
        self.last_search_time = datetime.now()
        
        return len(new_proxies_found)
    
    async def _background_searcher(self):
        """Фоновая задача автопоиска прокси"""
        await asyncio.sleep(60)  # Ждем минуту после запуска
        
        while self.auto_search_enabled:
            try:
                working_count = len([p for p in self.proxies if p.get('is_working')])
                
                if working_count < self.min_proxies_threshold:
                    logger.info("🔍 Рабочих прокси мало, запускаем автопоиск...")
                    await self._search_new_proxies()
                
                await asyncio.sleep(self.search_interval)
                
            except Exception as e:
                logger.error(f"❌ Ошибка в фоновом поиске: {e}")
                await asyncio.sleep(300)
    
    def _detect_proxy_type(self, proxy_str: str) -> str:
        """Определить тип прокси"""
        if proxy_str.startswith('socks5://'):
            return 'socks5'
        elif proxy_str.startswith('socks4://'):
            return 'socks4'
        elif proxy_str.startswith('http://'):
            return 'http'
        elif proxy_str.startswith('https://'):
            return 'https'
        else:
            return 'http'
    
    def _add_fallback_proxies(self):
        """Добавить fallback прокси из config/proxies.txt"""
        try:
            with open('config/proxies.txt', 'r') as f:
                fallback_proxies = []
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        fallback_proxies.append({
                            'address': f'http://{line}',
                            'type': 'http',
                            'region': None,
                            'failures': 0,
                            'successes': 0,
                            'last_used': None,
                            'last_checked': None,
                            'is_working': None,
                            'response_time': None,
                            'auto_added': False
                        })
                
                if fallback_proxies:
                    self.proxies = fallback_proxies
                    logger.info(f"✅ Загружено {len(self.proxies)} прокси из config/proxies.txt")
                    return
        except Exception as e:
            logger.warning(f"⚠️ Не удалось загрузить прокси из файла: {e}")
        
        # Если не удалось загрузить из файла, используем минимальный набор
        self.proxies = [
            {
                'address': 'http://185.162.228.100:3128',
                'type': 'http',
                'region': None,
                'failures': 0,
                'successes': 0,
                'last_used': None,
                'last_checked': None,
                'is_working': None,
                'response_time': None,
                'auto_added': False
            }
        ]
        logger.info(f"📝 Использованы минимальные fallback прокси")
    
    def get_current_proxy(self) -> Optional[Dict]:
        """Получить текущий рабочий прокси"""
        if not self.proxies:
            return None
        
        # Фильтруем только рабочие прокси
        working_proxies = [p for p in self.proxies if p.get('is_working') is not False]
        
        if not working_proxies:
            return None
        
        # Если текущий индекс выходит за границы, сбрасываем
        if self.current_proxy_index >= len(working_proxies):
            self.current_proxy_index = 0
        
        return working_proxies[self.current_proxy_index]
    
    def rotate_proxy(self) -> str:
        """Ротировать прокси"""
        if not self.proxies:
            return "direct"
        
        self.rotation_counter += 1
        
        # Фильтруем рабочие прокси
        available_proxies = [p for p in self.proxies if p.get('is_working') is not False and p['failures'] < 3]
        
        if not available_proxies:
            logger.warning("⚠️ Все прокси заблокированы, сброс счётчиков")
            for proxy in self.proxies:
                proxy['failures'] = 0
            available_proxies = [p for p in self.proxies if p.get('is_working') is not False]
        
        if not available_proxies:
            return "direct"
        
        next_proxy = random.choice(available_proxies)
        self.current_proxy_index = self.proxies.index(next_proxy)
        
        next_proxy['last_used'] = datetime.now()
        
        logger.info(f"🔄 Ротация прокси: {next_proxy['address']}")
        
        return next_proxy['address']
    
    def should_rotate(self) -> bool:
        """Проверить, нужна ли ротация"""
        return self.rotation_counter >= self.tasks_per_rotation
    
    def mark_proxy_success(self, proxy_address: Optional[str] = None):
        """Отметить успешное использование прокси"""
        if not proxy_address:
            proxy = self.get_current_proxy()
        else:
            proxy = next((p for p in self.proxies if p['address'] == proxy_address), None)
        
        if proxy:
            proxy['successes'] += 1
            proxy['is_working'] = True
            logger.debug(f"✅ Прокси {proxy['address']}: успех #{proxy['successes']}")
    
    def mark_proxy_failure(self, proxy_address: Optional[str] = None):
        """Отметить неудачу прокси и автоматически переключиться на рабочий"""
        if not proxy_address:
            proxy = self.get_current_proxy()
        else:
            proxy = next((p for p in self.proxies if p['address'] == proxy_address), None)
        
        if proxy:
            proxy['failures'] += 1
            logger.warning(f"❌ Прокси {proxy['address']}: провал #{proxy['failures']}")
            
            if proxy['failures'] >= 3:
                proxy['is_working'] = False
                logger.error(f"🚫 Прокси {proxy['address']} помечен как нерабочий")
                # Автоматически переключаемся на следующий рабочий прокси
                next_proxy = self.rotate_proxy()
                logger.info(f"🔄 Автопереключение на прокси: {next_proxy}")
                return next_proxy
        
        return None
    
    def get_proxy_for_requests(self) -> Optional[Dict]:
        """Получить прокси для библиотеки requests"""
        current = self.get_current_proxy()
        
        if not current:
            return None
        
        proxy_dict = {
            'http': current['address'],
            'https': current['address']
        }
        
        return proxy_dict
    
    def get_proxy_for_selenium(self) -> Optional[str]:
        """Получить прокси для Selenium"""
        current = self.get_current_proxy()
        
        if not current:
            return None
        
        return current['address']
    
    def get_stats(self) -> Dict:
        """Получить статистику прокси"""
        if not self.proxies:
            return {'total': 0, 'active': 0, 'blocked': 0, 'working': 0}
        
        working = sum(1 for p in self.proxies if p.get('is_working') is True)
        blocked = sum(1 for p in self.proxies if p['failures'] >= 3)
        active = len(self.proxies) - blocked
        
        return {
            'total': len(self.proxies),
            'active': active,
            'blocked': blocked,
            'working': working,
            'current': self.get_current_proxy()['address'] if self.get_current_proxy() else 'none',
            'rotation_count': self.rotation_counter,
            'last_check': self.last_check_time.strftime('%Y-%m-%d %H:%M:%S') if self.last_check_time else 'Never',
            'last_search': self.last_search_time.strftime('%Y-%m-%d %H:%M:%S') if self.last_search_time else 'Never'
        }
    
    def reset_all_failures(self):
        """Сбросить все счётчики провалов"""
        for proxy in self.proxies:
            proxy['failures'] = 0
        logger.info("🔄 Все счётчики провалов сброшены")
    
    async def force_check_now(self):
        """Принудительная проверка всех прокси прямо сейчас"""
        logger.info("🔄 Запущена принудительная проверка прокси...")
        return await self.check_all_proxies()
    
    async def force_search_now(self):
        """Принудительный поиск новых прокси прямо сейчас"""
        logger.info("🔍 Запущен принудительный поиск прокси...")
        return await self._search_new_proxies()
