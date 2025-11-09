import asyncio
import logging
from typing import List, Dict, Optional
from datetime import datetime
from automation.stealth_browser import TaskPayStealthBrowser

logger = logging.getLogger(__name__)

class TaskPayScraper:
    """Парсинг страниц TaskPay"""
    
    def __init__(self, browser: TaskPayStealthBrowser):
        self.browser = browser
    
    async def get_available_tasks(self) -> List[Dict]:
        """Получение списка доступных заданий"""
        logger.info("📋 Fetching available tasks")
        
        try:
            await self.browser.page.goto("https://taskpay.ru/tasks", wait_until="networkidle", timeout=15000)
            await asyncio.sleep(2)
            
            tasks = []
            task_elements = await self.browser.page.query_selector_all('.task-item')
            
            for element in task_elements[:20]:
                try:
                    task_data = await self._parse_task_element(element)
                    if task_data:
                        tasks.append(task_data)
                except Exception as e:
                    logger.error(f"Failed to parse task: {e}")
                    continue
            
            logger.info(f"✅ Found {len(tasks)} tasks")
            return tasks
            
        except Exception as e:
            logger.error(f"Failed to fetch tasks: {e}")
            return []
    
    async def _parse_task_element(self, element) -> Optional[Dict]:
        """Парсинг одного элемента задания"""
        try:
            title_el = await element.query_selector('.task-title')
            title = await title_el.inner_text() if title_el else "Unknown"
            
            price_el = await element.query_selector('.task-price')
            price_text = await price_el.inner_text() if price_el else "0"
            price = float(price_text.replace('₽', '').replace(',', '.').strip())
            
            type_el = await element.query_selector('.task-type')
            task_type = await type_el.inner_text() if type_el else "unknown"
            
            link_el = await element.query_selector('a.task-link')
            link = await link_el.get_attribute('href') if link_el else None
            
            return {
                "title": title,
                "price": price,
                "type": task_type,
                "link": link,
                "scraped_at": datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Task parsing error: {e}")
            return None
    
    async def get_task_details(self, task_url: str) -> Optional[Dict]:
        """Получение детальной информации о задании"""
        logger.info(f"🔍 Fetching task details: {task_url}")
        
        try:
            await self.browser.page.goto(task_url, wait_until="networkidle", timeout=15000)
            await asyncio.sleep(1)
            
            title_el = await self.browser.page.query_selector('h1.task-title')
            title = await title_el.inner_text() if title_el else "Unknown"
            
            desc_el = await self.browser.page.query_selector('.task-description')
            description = await desc_el.inner_text() if desc_el else ""
            
            price_el = await self.browser.page.query_selector('.task-reward')
            price_text = await price_el.inner_text() if price_el else "0"
            price = float(price_text.replace('₽', '').replace(',', '.').strip())
            
            requirements_el = await self.browser.page.query_selector('.task-requirements')
            requirements = await requirements_el.inner_text() if requirements_el else ""
            
            return {
                "title": title,
                "description": description,
                "price": price,
                "requirements": requirements,
                "url": task_url,
                "fetched_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to fetch task details: {e}")
            return None
    
    async def get_balance(self) -> float:
        """Получение текущего баланса"""
        logger.info("💰 Fetching balance")
        
        try:
            await self.browser.page.goto("https://taskpay.ru/dashboard", wait_until="networkidle", timeout=15000)
            await asyncio.sleep(1)
            
            balance_el = await self.browser.page.query_selector('.balance-amount')
            if balance_el:
                balance_text = await balance_el.inner_text()
                balance = float(balance_text.replace('₽', '').replace(',', '.').strip())
                logger.info(f"✅ Balance: {balance}₽")
                return balance
            
            return 0.0
            
        except Exception as e:
            logger.error(f"Failed to fetch balance: {e}")
            return 0.0
    
    async def get_completed_tasks_today(self) -> int:
        """Получение количества выполненных заданий сегодня"""
        logger.info("📊 Fetching completed tasks count")
        
        try:
            await self.browser.page.goto("https://taskpay.ru/history", wait_until="networkidle", timeout=15000)
            await asyncio.sleep(1)
            
            today_tasks = await self.browser.page.query_selector_all('.task-history-item.today')
            count = len(today_tasks)
            
            logger.info(f"✅ Completed today: {count} tasks")
            return count
            
        except Exception as e:
            logger.error(f"Failed to fetch completed tasks: {e}")
            return 0
