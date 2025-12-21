import asyncio
import json
from datetime import datetime
from typing import List, Dict, Optional, Set
from playwright.async_api import async_playwright, Page, TimeoutError as PlaywrightTimeout
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('telegram_parser.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class TelegramWebParser:
    def __init__(self, headless: bool = False, timeout: int = 30000, filter_channels: bool = False):
        self.headless = headless
        self.default_timeout = timeout
        self.filter_channels = filter_channels
        self.processed_channels: Set[str] = set()
        
        self.selectors = {
            'chatlist': '.chatlist',
            'channel_item': 'a[href*="#-"]',
            'channel_title': '.peer-title, .chat-title',
            'channel_info_button': '.chat-info-container, .chat-info, .sidebar-header, .chat-info-main, .person',
            'right_sidebar': '.sidebar-right, .right-column, .chat-info-wrapper',
            'invite_links': '.row-title:has-text("Invite Link"), .row:has-text("Invite Links"), .row:has-text("Link")',
            'invite_link_items': 'input[value*="t.me/"], .row-title:has-text("t.me/"), a[href*="t.me/"]',
            'subscriber_count': '.members .count, .row-subtitle:has-text("subscriber"), .chat-info-subtitle',
            'member_list': '.chatlist .user, .user-item, .members-list .user',
            'join_button': 'button.btn-primary:has-text("Join"), button:has-text("Join Channel"), button:has-text("Subscribe")',
            'members_section': '.row:has-text("Members"), .members-header, .chat-info-section:has-text("Members")'
        }
        
        self.target_channel_keywords = ["ALT.КОД", "ALT.CODE", "АЛЬТ.КОД"]
    
    async def setup_page(self, page: Page) -> None:
        page.set_default_timeout(self.default_timeout)
        page.on("pageerror", lambda exc: logger.error(f"Page error: {exc}"))
        page.on("crash", lambda: logger.error("Page crashed!"))
        await page.set_viewport_size({"width": 1920, "height": 1080})
    
    async def wait_for_auth(self, page: Page) -> bool:
        logger.info("⏳ Очікуємо авторизацію користувача...")
        try:
            await page.wait_for_selector(self.selectors['chatlist'], timeout=60000, state='visible')
            logger.info("✅ Авторизація успішна!")
            return True
        except PlaywrightTimeout:
            logger.error("❌ Таймаут авторизації")
            return False
    
    async def get_channel_list(self, page: Page) -> List[Dict]:
        channels = []
        try:
            await page.wait_for_selector(self.selectors['channel_item'], timeout=10000)
            channels_data = await page.evaluate(f"""
                () => {{
                    const channels = document.querySelectorAll('{self.selectors['channel_item']}');
                    return Array.from(channels).map((el, index) => {{
                        const href = el.getAttribute('href');
                        const text = el.innerText || '';
                        const rect = el.getBoundingClientRect();
                        return {{
                            index: index,
                            href: href,
                            text: text,
                            visible: rect.width > 0 && rect.height > 0
                        }};
                    }});
                }}
            """)
            channels = [ch for ch in channels_data if ch['visible']]
            logger.info(f"📊 Знайдено {len(channels)} каналів")
        except Exception as e:
            logger.error(f"❌ Помилка отримання списку каналів: {e}")
        return channels
    
    async def navigate_to_channel(self, page: Page, channel_href: str) -> bool:
        if channel_href in self.processed_channels:
            logger.info(f"⏭️ Канал {channel_href} вже оброблений")
            return False
        async def attempt_navigation():
            try:
                await page.goto(f'https://web.telegram.org/k/{channel_href}', wait_until='domcontentloaded', timeout=60000)
                await asyncio.sleep(3)
                # Try waiting for title, but proceed if it fails
                try:
                    await page.wait_for_selector(self.selectors['channel_title'], timeout=15000, state='visible')
                except PlaywrightTimeout:
                    logger.warning(f"⚠️ Таймаут очікування заголовка каналу {channel_href}, але продовжуємо")
                return True
            except Exception as e:
                logger.error(f"❌ Помилка навігації до каналу {channel_href}: {e}")
                return False
        return await TelegramParserUtils.retry_with_backoff(attempt_navigation, max_retries=3, backoff_factor=2.0)
    
    async def check_channel_relevance(self, page: Page) -> tuple[bool, str]:
        if not self.filter_channels:
            return True, ""
        try:
            title_element = await page.wait_for_selector(self.selectors['channel_title'], timeout=7000, state='visible')
            if title_element:
                channel_name = await title_element.inner_text()
                is_relevant = any(keyword in channel_name for keyword in self.target_channel_keywords)
                return is_relevant, channel_name
        except Exception as e:
            logger.error(f"❌ Помилка перевірки релевантності: {e}")
        return False, ""
    
    async def open_channel_info(self, page: Page) -> bool:
        try:
            # Try multiple selectors for the info button
            for selector in self.selectors['channel_info_button'].split(', '):
                try:
                    info_button = await page.wait_for_selector(selector, timeout=7000, state='visible')
                    if info_button:
                        await info_button.click()
                        await asyncio.sleep(2)
                        sidebar = await page.wait_for_selector(self.selectors['right_sidebar'], timeout=7000)
                        if sidebar:
                            return True
                except PlaywrightTimeout:
                    continue
            # Fallback: Try clicking the channel title
            try:
                title_button = await page.wait_for_selector(self.selectors['channel_title'], timeout=7000, state='visible')
                if title_button:
                    await title_button.click()
                    await asyncio.sleep(2)
                    sidebar = await page.wait_for_selector(self.selectors['right_sidebar'], timeout=7000)
                    if sidebar:
                        return True
            except PlaywrightTimeout:
                pass
            logger.warning("⚠️ Не знайдено жоден селектор для відкриття інформації")
            return False
        except Exception as e:
            logger.error(f"❌ Помилка відкриття інформації: {e}")
            return False
    
    async def collect_invite_links(self, page: Page) -> List[str]:
        try:
            await page.wait_for_selector(self.selectors['invite_links'], timeout=7000)
            invite_data = await page.evaluate(f"""
                () => {{
                    const links = [];
                    document.querySelectorAll('{self.selectors['invite_link_items']}').forEach(el => {{
                        const value = el.value || el.innerText || el.getAttribute('href');
                        if (value && value.includes('t.me/')) links.push(value);
                    }});
                    return links;
                }}
            """)
            return invite_data
        except Exception as e:
            logger.error(f"❌ Помилка збору посилань: {e}")
            return []
    
    async def open_invite_link_and_collect_members(self, page: Page, invite_link: str) -> Dict:
        data = {
            'invite_link': invite_link,
            'members_sample': [],
            'success': False,
            'error': None
        }
        try:
            logger.info(f"📍 Обробка запрошувального посилання: {invite_link}")
            await page.goto(invite_link, wait_until='domcontentloaded', timeout=60000)
            await asyncio.sleep(3)
            
            # Try joining if needed
            try:
                join_button = await page.query_selector(self.selectors['join_button'])
                if join_button:
                    await join_button.click()
                    await asyncio.sleep(3)
            except:
                pass
            
            # Open channel info
            if not await self.open_channel_info(page):
                data['error'] = "Не вдалося відкрити інформацію"
                return data
            
            # Open members section
            try:
                members_section = await page.wait_for_selector(self.selectors['members_section'], timeout=7000)
                if members_section:
                    await members_section.click()
                    await asyncio.sleep(2)
            except:
                pass
            
            # Collect members
            members = await page.evaluate("""
                () => {
                    const sample = [];
                    document.querySelectorAll('.chatlist .user .title, .user-item .title, .members-list .user .title').forEach((el, index) => {
                        if (index < 50) sample.push(el.innerText);
                    });
                    return sample;
                }
            """)
            data['members_sample'] = members
            data['success'] = True
            logger.info(f"✅ Зібрано {len(members)} учасників для {invite_link}")
        except Exception as e:
            data['error'] = str(e)
            logger.error(f"❌ Помилка для {invite_link}: {e}")
        return data
    
    async def collect_channel_data(self, page: Page, channel_href: str) -> Dict:
        data = {
            'channel_href': channel_href,
            'channel_name': None,
            'subscriber_count': None,
            'invite_links': [],
            'success': False,
            'error': None
        }
        try:
            if not await self.navigate_to_channel(page, channel_href):
                data['error'] = "Не вдалося перейти до каналу"
                return data
            is_relevant, channel_name = await self.check_channel_relevance(page)
            data['channel_name'] = channel_name
            if not is_relevant:
                data['error'] = "Канал не релевантний"
                return data
            logger.info(f"✅ Обробляємо канал: {channel_name}")
            if not await self.open_channel_info(page):
                data['error'] = "Не вдалося відкрити інформацію"
                return data
            channel_info = await page.evaluate("""
                () => {
                    let sub_count = null;
                    const subEl = document.querySelector('.members .count, .row-subtitle:has-text("subscriber"), .chat-info-subtitle');
                    if (subEl) sub_count = subEl.innerText;
                    return {subscriber_count: sub_count};
                }
            """)
            data['subscriber_count'] = channel_info['subscriber_count']
            data['invite_links'] = await self.collect_invite_links(page)
            data['success'] = True
            self.processed_channels.add(channel_href)
        except Exception as e:
            data['error'] = str(e)
        return data
    
    async def run(self) -> List[Dict]:
        results = []
        invite_results = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=self.headless,
                args=['--disable-blink-features=AutomationControlled']
            )
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            page = await context.new_page()
            await self.setup_page(page)
            try:
                await page.goto('https://web.telegram.org/k/', wait_until='domcontentloaded')
                if not await self.wait_for_auth(page):
                    return results
                channels = await self.get_channel_list(page)
                if not channels:
                    return results
                for channel in channels:
                    channel_data = await self.collect_channel_data(page, channel['href'])
                    if channel_data['success']:
                        results.append(channel_data)
                        for link in channel_data['invite_links']:
                            invite_data = await self.open_invite_link_and_collect_members(page, link)
                            invite_results.append(invite_data)
                            await asyncio.sleep(2)
                        break
            except Exception as e:
                logger.error(f"💥 Критична помилка: {e}")
            finally:
                self.save_results(results + invite_results)
                await browser.close()
        return results + invite_results
    
    def save_results(self, results: List[Dict]) -> None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"telegram_parse_{timestamp}.json"
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        logger.info(f"💾 Результати збережено: {filename}")

class TelegramParserUtils:
    @staticmethod
    async def extract_channel_id(href: str) -> Optional[str]:
        if '#' in href:
            return href.split('#')[-1]
        return None
    
    @staticmethod
    def validate_invite_link(link: str) -> bool:
        return 't.me/' in link or 'telegram.me/' in link
    
    @staticmethod
    async def retry_with_backoff(func, max_retries: int = 3, backoff_factor: float = 2.0):
        for attempt in range(max_retries):
            try:
                return await func()
            except Exception as e:
                if attempt == max_retries - 1:
                    raise e
                wait_time = backoff_factor ** attempt
                logger.warning(f"Спроба {attempt + 1} провалилась, чекаємо {wait_time}с...")
                await asyncio.sleep(wait_time)

if __name__ == "__main__":
    import argparse
    parser_args = argparse.ArgumentParser(description='Telegram Web Parser')
    parser_args.add_argument('--headless', action='store_true', help='Запуск у headless режимі')
    parser_args.add_argument('--filter', action='store_true', help='Фільтрувати тільки ALT.КОД канали')
    parser_args.add_argument('--timeout', type=int, default=30000, help='Таймаут в мілісекундах')
    args = parser_args.parse_args()
    parser = TelegramWebParser(
        headless=args.headless,
        timeout=args.timeout,
        filter_channels=args.filter
    )
    asyncio.run(parser.run())