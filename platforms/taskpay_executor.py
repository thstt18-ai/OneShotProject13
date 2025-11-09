import asyncio
import logging
import random
from typing import Dict, Optional
from datetime import datetime
from automation.stealth_browser import TaskPayStealthBrowser
from automation.human_emulator import HumanEmulator

logger = logging.getLogger(__name__)

class TaskPayExecutor:
    """Выполнение заданий через браузер"""
    
    def __init__(self, browser: TaskPayStealthBrowser, human: HumanEmulator):
        self.browser = browser
        self.human = human
    
    async def execute_task(self, task: Dict) -> bool:
        """РЕАЛЬНОЕ выполнение одного задания с прогресс-логированием"""
        task_title = task.get('title', 'Unknown')
        logger.info(f"🎯 [1/5] Starting task: {task_title}")
        
        try:
            if not task.get('link'):
                logger.error("❌ No task link provided")
                return False
            
            # Проверка браузера
            if not self.browser.page:
                raise RuntimeError("Browser page is not initialized")
            
            logger.info(f"📡 [2/5] Navigating to task page...")
            await self.browser.page.goto(task['link'], wait_until="networkidle", timeout=15000)
            
            logger.info(f"📖 [3/5] Reading task description...")
            await self.human.reading_delay(task.get('description', ''))
            
            task_type = task.get('type', '').lower()
            
            logger.info(f"⚙️ [4/5] Executing task action (type: {task_type})...")
            if 'subscribe' in task_type or 'подписка' in task_type:
                success = await self._execute_subscribe_task()
            elif 'like' in task_type or 'лайк' in task_type:
                success = await self._execute_like_task()
            elif 'comment' in task_type or 'комментарий' in task_type:
                success = await self._execute_comment_task()
            elif 'visit' in task_type or 'посещение' in task_type:
                success = await self._execute_visit_task()
            else:
                success = await self._execute_generic_task()
            
            if success:
                logger.info(f"📤 [5/5] Submitting task result...")
                await self._submit_task_result()
                logger.info(f"✅ [COMPLETE] Task finished: {task_title}")
                return True
            else:
                logger.warning(f"❌ [FAILED] Task failed: {task_title}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Task execution error: {e}")
            
            # Сохраняем скриншот для дебага
            if self.browser.page:
                try:
                    screenshot_path = f"logs/task_error_{int(datetime.now().timestamp())}.png"
                    await self.browser.page.screenshot(path=screenshot_path)
                    logger.info(f"📸 Error screenshot saved: {screenshot_path}")
                except:
                    pass
            
            return False
    
    async def _execute_subscribe_task(self) -> bool:
        """Выполнение задания на подписку"""
        logger.info("📺 Executing subscribe task")
        
        try:
            if not self.browser.page:
                raise RuntimeError("Browser page is not initialized")
            
            await self.human.thinking_pause(2, 5)
            
            subscribe_button = await self.browser.page.query_selector('button.subscribe, button.follow, a.subscribe-link')
            if not subscribe_button:
                logger.error("Subscribe button not found")
                return False
            
            await self.human.random_mouse_movement(self.browser.page)
            await self.human.human_delay(1000, 2000)
            
            await subscribe_button.click()
            await self.human.human_delay(2000, 4000)
            
            logger.info("✅ Subscribe task completed")
            return True
            
        except Exception as e:
            logger.error(f"Subscribe task error: {e}")
            return False
    
    async def _execute_like_task(self) -> bool:
        """Выполнение задания на лайк"""
        logger.info("👍 Executing like task")
        
        try:
            if not self.browser.page:
                raise RuntimeError("Browser page is not initialized")
            
            await self.human.thinking_pause(1, 3)
            
            like_button = await self.browser.page.query_selector('button.like, button.thumbs-up, .like-button')
            if not like_button:
                logger.error("Like button not found")
                return False
            
            await self.human.random_mouse_movement(self.browser.page)
            await like_button.click()
            await self.human.human_delay(1000, 2000)
            
            logger.info("✅ Like task completed")
            return True
            
        except Exception as e:
            logger.error(f"Like task error: {e}")
            return False
    
    async def _execute_comment_task(self) -> bool:
        """Выполнение задания на комментарий"""
        logger.info("💬 Executing comment task")
        
        try:
            if not self.browser.page:
                raise RuntimeError("Browser page is not initialized")
            
            await self.human.thinking_pause(3, 8)
            
            comment_input = await self.browser.page.query_selector('textarea.comment, input.comment, #comment-input')
            if not comment_input:
                logger.error("Comment input not found")
                return False
            
            comments = [
                "Интересно!",
                "Отличный контент!",
                "Спасибо за информацию",
                "Очень полезно",
                "Хорошая работа!"
            ]
            
            import random
            comment_text = random.choice(comments)
            
            await comment_input.click()
            await self.human.human_delay(500, 1000)
            
            wpm = self.human.get_typing_wpm()
            await self.browser.human_typing('textarea.comment, input.comment, #comment-input', comment_text, wpm=wpm)
            
            await self.human.human_delay(1000, 2000)
            
            if not self.browser.page:
                raise RuntimeError("Browser page is not initialized")
            submit_button = await self.browser.page.query_selector('button.submit-comment, button[type="submit"]')
            if submit_button:
                await submit_button.click()
                await self.human.human_delay(2000, 3000)
            
            logger.info("✅ Comment task completed")
            return True
            
        except Exception as e:
            logger.error(f"Comment task error: {e}")
            return False
    
    async def _execute_visit_task(self) -> bool:
        """Выполнение задания на посещение"""
        logger.info("🌐 Executing visit task")
        
        try:
            if not self.browser.page:
                raise RuntimeError("Browser page is not initialized")
            
            visit_link = await self.browser.page.query_selector('a.visit-link, a.external-link')
            if not visit_link:
                logger.error("Visit link not found")
                return False
            
            url = await visit_link.get_attribute('href')
            if url:
                if not self.browser.context:
                    raise RuntimeError("Browser context is not initialized")
                new_page = await self.browser.context.new_page()
                await new_page.goto(url, wait_until="networkidle", timeout=15000)
                
                await self.human.random_scroll(new_page)
                await asyncio.sleep(random.randint(10, 30))
                
                await new_page.close()
            
            logger.info("✅ Visit task completed")
            return True
            
        except Exception as e:
            logger.error(f"Visit task error: {e}")
            return False
    
    async def _execute_generic_task(self) -> bool:
        """Выполнение универсального задания"""
        logger.info("⚙️ Executing generic task")
        
        try:
            if not self.browser.page:
                raise RuntimeError("Browser page is not initialized")
            
            await self.human.random_scroll(self.browser.page)
            await self.human.thinking_pause(5, 15)
            
            complete_button = await self.browser.page.query_selector('button.complete-task, button.done, button.finish')
            if complete_button:
                await complete_button.click()
                await self.human.human_delay(2000, 4000)
            
            logger.info("✅ Generic task completed")
            return True
            
        except Exception as e:
            logger.error(f"Generic task error: {e}")
            return False
    
    async def _submit_task_result(self):
        """Отправка результата задания"""
        try:
            if not self.browser.page:
                raise RuntimeError("Browser page is not initialized")
            
            submit_button = await self.browser.page.query_selector('button.submit-result, button.send-result')
            if submit_button:
                await self.human.human_delay(1000, 2000)
                await submit_button.click()
                await self.human.human_delay(2000, 3000)
                logger.info("📤 Task result submitted")
        except Exception as e:
            logger.error(f"Submit error: {e}")
