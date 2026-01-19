import asyncio
import json
import logging
import threading
import queue
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass, asdict
from playwright.async_api import async_playwright, Page
from telethon import TelegramClient
from telethon.tl.functions.channels import GetAdminedPublicChannelsRequest, GetParticipantRequest
from telethon.tl.functions.messages import GetDialogsRequest
from telethon.tl.types import InputPeerEmpty, ChannelParticipantAdmin, ChannelParticipantCreator
import colorama
from colorama import Fore, Style
from config import API_ID, API_HASH, PHONE
@dataclass
class Subscriber:
    username: str
    name: str
    join_date: str = ""

@dataclass
class InviteLink:
    url: str
    subscribers_count: int
    subscribers: List[Subscriber]
@dataclass
class ChannelData:
    name: str
    username: Optional[str]
    total_subscribers: int
    invite_links: List[InviteLink]
    admin_rights: Optional[str] = None
    error: Optional[str] = None
    timestamp: str = ""


# Збільш таймаути та зроби більш повільний парсинг
DELAYS = {
    'after_click': 3,        # замість 1
    'after_navigation': 5,   # замість 2
    'between_users': 0.5,    # новий
    'page_load': 10          # новий
}

colorama.init()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('telegram_admin_parser.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class RealTimeConsole:
    def __init__(self):
        self.command_queue = queue.Queue()
        self.running = False
        self.parser_ref = None

    def start(self, parser_ref):
        self.parser_ref = parser_ref
        self.running = True
        self.console_thread = threading.Thread(target=self._console_loop, daemon=True)
        self.console_thread.start()

    def stop(self):
        self.running = False

    def _console_loop(self):
        print(f"\n{Fore.YELLOW}🎮 REAL-TIME CONSOLE ACTIVE{Style.RESET_ALL}")
        print(f"{Fore.CYAN}Available commands:{Style.RESET_ALL}")
        print(f"  {Fore.GREEN}click <selector> - Click an element")
        print(f"  {Fore.GREEN}find <selector> - Find elements")
        print(f"  {Fore.GREEN}text <selector> - Get element text")
        print(f"  {Fore.GREEN}wait <selector> - Wait for element")
        print(f"  {Fore.GREEN}reload - Reload page")
        print(f"  {Fore.GREEN}screenshot - Take screenshot")
        print(f"  {Fore.GREEN}parse_channel <title> - Parse specific channel")
        print(f"  {Fore.GREEN}next_channel - Skip to next channel")
        print(f"  {Fore.GREEN}save_and_exit - Save results and exit")
        print(f"  {Fore.GREEN}exit - Exit without saving")
        print(f"  {Fore.GREEN}debug - Enter debug mode for manual commands")
        print(f"{Fore.YELLOW}Enter commands for real-time interaction:{Style.RESET_ALL}\n")

        while self.running:
            try:
                command = input(f"{Fore.MAGENTA}parser> {Style.RESET_ALL}").strip()
                if command:
                    if command.lower() == 'exit':
                        print(f"{Fore.RED}👋 Exiting...{Style.RESET_ALL}")
                        self.running = False
                        if self.parser_ref:
                            self.parser_ref.should_exit = True
                        break
                    self.command_queue.put(command)
            except (EOFError, KeyboardInterrupt):
                print(f"\n{Fore.RED}👋 Exiting console...{Style.RESET_ALL}")
                self.running = False
                if self.parser_ref:
                    self.parser_ref.should_exit = True
                break

    async def get_command(self):
        try:
            return self.command_queue.get_nowait()
        except queue.Empty:
            return None


class TelegramAdminParser:
    SELECTORS = {
        'chat_list': ['#folders-container > div > div.chatlist-top.has-contacts > ul > a > div.c-ripple'],
        'channel_name': [
            '#column-center > div.chats-container.tabs-container > div > div.sidebar-header.topbar.has-avatar.is-pinned-message-shown > div.chat-info-container > div.chat-info > div > div.content > div.top > div > span',
            '.chat-title'
        ],
        'edit_button': [
            '#column-right > div > div > div.sidebar-header > div > div.transition-item.active > button > div',
            'button:has-text("Edit")'
        ],
        'invite_links_button': [
            '#column-right > div > div.tabs-tab.sidebar-slider-item.scrollable-y-bordered.edit-peer-container.edit-group-container.active.scrolled-end > div.sidebar-content > div > div:nth-child(3) > div.sidebar-left-section > div > div:nth-child(1) > div.c-ripple',
            'div:has-text("Invite links")'
        ],
        'joined_links': [
            'div:has-text("joined")'
        ],
        'joined_count': [
            '#column-right > div > div.tabs-tab.sidebar-slider-item.scrolled-start.scrolled-end.scrollable-y-bordered.active > div.selector.selector-round.selector-right > div > div > div.sidebar-left-section-container.selector-list-section-container > div > div:nth-child(2) > div > span'
        ],
        'link_name': [
            '#column-right > div > div.tabs-tab.sidebar-slider-item.scrolled-start.scrolled-end.scrollable-y-bordered.active > div.selector.selector-round.selector-right > div > div > div:nth-child(3) > div > div > div.invite-link-container > div > div.c-ripple'
        ],
        'users': [
            '#column-right > div > div.tabs-tab.sidebar-slider-item.scrolled-start.scrolled-end.scrollable-y-bordered.active > div.selector.selector-round.selector-right > div > div > div.sidebar-left-section-container.selector-list-section-container > div > div.sidebar-left-section-content.selector-list-section-content > ul > a'
        ],
        'back_link': [
            '#column-right > div > div.tabs-tab.sidebar-slider-item.scrolled-start.scrolled-end.scrollable-y-bordered.active > div.sidebar-header > button'
        ],
        'back_invites': [
            '#column-right > div > div.tabs-tab.sidebar-slider-item.scrollable-y-bordered.chat-folders-container.chat-discussion-container.active > div.sidebar-header > button'
        ],
        'back_edit': [
            '#column-right > div > div.tabs-tab.sidebar-slider-item.scrollable-y-bordered.edit-peer-container.edit-group-container.active > div.sidebar-header > button'
        ],
        'back_to_chat_list': ['#column-center > div > div.sidebar-header > button.back-button']
    }

    def __init__(self, headless: bool = False, interactive: bool = True):
        self.headless = headless
        self.interactive = interactive
        self.client = TelegramClient('telegram_session', API_ID, API_HASH)
        self.results_dir = Path("fixed_results")
        self.results_dir.mkdir(exist_ok=True)
        self.session_dir = Path("telegram_web_session")
        self.session_dir.mkdir(exist_ok=True)
        self.channels_data = []
        self.admin_channels = []
        self.admin_titles = []
        self.should_exit = False
        self.paused = False
        self.debug_mode = False
        self.page: Optional[Page] = None
        self.context = None
        if self.interactive:
            self.console = RealTimeConsole()

    async def check_console_commands(self):
        if not self.interactive or not hasattr(self, 'console'):
            return False
        command = await self.console.get_command()
        if command:
            await self.execute_console_command(command)
            return True
        return False

    async def wait_with_command_check(self, seconds: float):
        step = 0.1
        steps = int(seconds / step)
        for _ in range(steps):
            if self.should_exit:
                return True
            if await self.check_console_commands():
                return True
            await asyncio.sleep(step)
        return False

    async def execute_console_command(self, command: str) -> bool:
        if not self.page:
            print(f"{Fore.RED}❌ Page not loaded{Style.RESET_ALL}")
            return False
        try:
            parts = command.split(' ', 1)
            cmd = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ''
            if cmd == 'click' and args:
                await self._handle_click_command(args)
            elif cmd == 'find' and args:
                await self._handle_find_command(args)
            elif cmd == 'text' and args:
                await self._handle_text_command(args)
            elif cmd == 'wait' and args:
                await self._handle_wait_command(args)
            elif cmd == 'reload':
                await self._handle_reload_command()
            elif cmd == 'screenshot':
                await self._handle_screenshot_command()
            elif cmd == 'parse_channel' and args:
                await self._handle_parse_channel_command(args)
            elif cmd == 'next_channel':
                self.paused = True
                print(f"{Fore.YELLOW}⏭️ Skipping to next channel{Style.RESET_ALL}")
            elif cmd == 'save_and_exit':
                self.should_exit = True
                await self.save_results()
                print(f"{Fore.GREEN}💾 Results saved, exiting{Style.RESET_ALL}")
            elif cmd == 'debug':
                self.debug_mode = True
                self.paused = True
                print(f"{Fore.GREEN}🐞 Entered debug mode. Enter commands manually.{Style.RESET_ALL}")
            else:
                print(f"{Fore.RED}❌ Unknown command: {command}{Style.RESET_ALL}")
            return True
        except Exception as e:
            print(f"{Fore.RED}❌ Command error '{command}': {e}{Style.RESET_ALL}")
            logger.error(f"Command execution error: {e}")
            return False

    async def _handle_click_command(self, selector: str):
        for attempt in range(3):  # 3 спроби замість 2
            try:
                print(f"{Fore.YELLOW}🖱️ Clicking: {selector} (Attempt {attempt + 1}){Style.RESET_ALL}")

                # Чекаємо елемент довше
                element = await self.page.wait_for_selector(
                    selector,
                    timeout=15000,  # було 10000
                    state='visible'
                )

                if element:
                    # Скролимо до елемента перед кліком
                    await element.scroll_into_view_if_needed()
                    await asyncio.sleep(0.5)

                    await element.click()
                    print(f"{Fore.GREEN}✅ Clicked: {selector}{Style.RESET_ALL}")

                    # Більша затримка після кліка
                    await self.wait_with_command_check(DELAYS['after_click'])
                    return True
                else:
                    print(f"{Fore.RED}❌ Element not found: {selector}{Style.RESET_ALL}")

            except Exception as e:
                print(f"{Fore.RED}❌ Failed to click {selector}: {e}{Style.RESET_ALL}")
                logger.error(f"Click error {selector}: {e}")

            if attempt < 2:
                await self.wait_with_command_check(DELAYS['after_navigation'])

        print(f"{Fore.RED}❌ Failed after 3 attempts{Style.RESET_ALL}")
        return False

    async def _handle_find_command(self, selector: str):
        try:
            elements = await self.page.query_selector_all(selector)
            if elements:
                print(f"{Fore.GREEN}✅ Found {len(elements)} elements:{Style.RESET_ALL}")
                for i, element in enumerate(elements[:10], 1):
                    text = (await element.text_content() or "").strip()[:100]
                    is_visible = await element.is_visible()
                    print(f"  {i}. {'👁️' if is_visible else '👻'} {text}")
            else:
                print(f"{Fore.RED}❌ No elements found: {selector}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Find error {selector}: {e}{Style.RESET_ALL}")

    async def _handle_text_command(self, selector: str):
        try:
            element = await self.page.query_selector(selector)
            if element:
                text = await element.text_content()
                is_visible = await element.is_visible()
                print(f"{Fore.GREEN}📝 Text ({'visible' if is_visible else 'hidden'}):{Style.RESET_ALL} {text}")
            else:
                print(f"{Fore.RED}❌ Element not found: {selector}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Text error {selector}: {e}{Style.RESET_ALL}")

    async def _handle_wait_command(self, selector: str):
        try:
            print(f"{Fore.YELLOW}⏳ Waiting for: {selector}{Style.RESET_ALL}")
            element = await self.page.wait_for_selector(selector, timeout=30000, state='visible')
            print(f"{Fore.GREEN}✅ Element appeared: {selector}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Wait error {selector}: {e}{Style.RESET_ALL}")

    async def _handle_reload_command(self):
        try:
            print(f"{Fore.YELLOW}🔄 Reloading page{Style.RESET_ALL}")
            await self.page.reload(timeout=120000, wait_until='domcontentloaded')
            print(f"{Fore.GREEN}✅ Page reloaded{Style.RESET_ALL}")
            await self.wait_with_command_check(2)
        except Exception as e:
            print(f"{Fore.RED}❌ Reload error: {e}{Style.RESET_ALL}")
            logger.error(f"Reload error: {e}")

    async def _handle_screenshot_command(self):
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{timestamp}.png"
            await self.page.screenshot(path=filename, full_page=True)
            print(f"{Fore.GREEN}📸 Screenshot saved: {filename}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Screenshot error: {e}{Style.RESET_ALL}")
            logger.error(f"Screenshot error: {e}")

    async def _handle_parse_channel_command(self, channel_title: str):
        channel = next((c for c in self.admin_channels if c['title'].lower() == channel_title.lower()), None)
        if channel:
            print(f"{Fore.YELLOW}🔍 Parsing channel: {channel['title']}{Style.RESET_ALL}")
            await self.parse_channel_invites(channel)
        else:
            print(f"{Fore.RED}❌ Channel not found: {channel_title}{Style.RESET_ALL}")

    async def get_admin_channels(self):
        print(f"{Fore.YELLOW}🔍 Fetching admin channels...{Style.RESET_ALL}")
        try:
            result = await self.client(GetAdminedPublicChannelsRequest())
            for chat in result.chats:
                channel_info = {
                    'title': chat.title,
                    'username': getattr(chat, 'username', None),
                    'participants_count': getattr(chat, 'participants_count', 0),
                    'id': chat.id
                }
                if channel_info not in self.admin_channels:
                    self.admin_channels.append(channel_info)

            dialogs = await self.client(GetDialogsRequest(
                offset_date=None,
                offset_id=0,
                offset_peer=InputPeerEmpty(),
                limit=100,
                hash=0
            ))
            for dialog in dialogs.chats:
                if hasattr(dialog, 'megagroup') or hasattr(dialog, 'broadcast'):
                    channel_info = {
                        'title': dialog.title,
                        'username': getattr(dialog, 'username', None),
                        'participants_count': getattr(dialog, 'participants_count', 0),
                        'id': dialog.id
                    }
                    try:
                        participant = await self.client(GetParticipantRequest(channel=dialog, participant=await self.client.get_me()))
                        if isinstance(participant.participant, (ChannelParticipantAdmin, ChannelParticipantCreator)):
                            if channel_info not in self.admin_channels:
                                self.admin_channels.append(channel_info)
                    except Exception:
                        pass
            print(f"{Fore.GREEN}✅ Found {len(self.admin_channels)} admin channels{Style.RESET_ALL}")
            print(f"{Fore.CYAN}Admin channel titles:{Style.RESET_ALL}")
            self.admin_titles = [channel['title'] for channel in self.admin_channels]
            for title in self.admin_titles:
                print(f"  - {title}")
        except Exception as e:
            print(f"{Fore.RED}❌ Error fetching admin channels: {e}{Style.RESET_ALL}")
            logger.error(f"Error fetching admin channels: {e}")

    async def verify_channel(self, channel: dict) -> bool:
        import difflib
        def title_similarity(title1, title2):
            normalized1 = ''.join(c.lower() for c in title1 if c.isalpha())
            normalized2 = ''.join(c.lower() for c in title2 if c.isalpha())
            similarity = difflib.SequenceMatcher(None, normalized1, normalized2).ratio()
            print(f"{Fore.YELLOW}Similarity between '{title1}' and '{title2}': {similarity:.2%}{Style.RESET_ALL}")
            return similarity >= 0.7

        try:
            for selector in self.SELECTORS['channel_name']:
                element = await self.page.query_selector(selector)
                if element:
                    title = (await element.text_content() or "").strip()
                    print(f"{Fore.YELLOW}Comparing page title '{title}' with admin title '{channel['title']}'{Style.RESET_ALL}")
                    if title and title_similarity(title, channel['title']):
                        print(f"{Fore.GREEN}✅ Verified channel: {title} (Title match success){Style.RESET_ALL}")
                        return True
                    else:
                        print(f"{Fore.RED}❌ Title mismatch: '{title}' vs '{channel['title']}'{Style.RESET_ALL}")
                        url = self.page.url
                        print(f"{Fore.YELLOW}Checking URL: {url}{Style.RESET_ALL}")
                        if channel['username'] and f"@{channel['username']}" in url:
                            print(f"{Fore.GREEN}✅ Verified channel: {title} (URL username match: @{channel['username']}){Style.RESET_ALL}")
                            return True
                        elif str(channel.get('id', '')) in url:
                            print(f"{Fore.GREEN}✅ Verified channel: {title} (URL ID match: {channel['id']}){Style.RESET_ALL}")
                            return True
                        else:
                            print(f"{Fore.RED}❌ URL mismatch: No matching username or ID in {url}{Style.RESET_ALL}")
            print(f"{Fore.RED}❌ Channel verification failed for {channel['title']}{Style.RESET_ALL}")
            return False
        except Exception as e:
            print(f"{Fore.RED}❌ Verification error for {channel['title']}: {e}{Style.RESET_ALL}")
            logger.error(f"Verification error for {channel['title']}: {e}")
            return False

    async def select_channel_from_list(self):
        print(f"{Fore.YELLOW}🔍 Iterating through chat list to find admin channels...{Style.RESET_ALL}")
        try:
            import difflib
            def title_similarity(title1, title2):
                normalized1 = ''.join(c.lower() for c in title1 if c.isalpha())
                normalized2 = ''.join(c.lower() for c in title2 if c.isalpha())
                similarity = difflib.SequenceMatcher(None, normalized1, normalized2).ratio()
                print(f"{Fore.YELLOW}Similarity between '{title1}' and '{title2}': {similarity:.2%}{Style.RESET_ALL}")
                return similarity >= 0.7

            chat_list_selector = '#folders-container > div > div.chatlist-top.has-contacts > ul > a'
            for i in range(1, 100):
                # Check if chat list is visible
                chat_list_visible = await self.page.query_selector(chat_list_selector)
                if not chat_list_visible:
                    print(f"{Fore.YELLOW}⚠️ Chat list not visible, navigating back{Style.RESET_ALL}")
                    try:
                        await self.page.go_back(timeout=10000, wait_until='domcontentloaded')
                        print(f"{Fore.GREEN}✅ Navigated back to chat list{Style.RESET_ALL}")
                        await self.wait_with_command_check(2)
                    except Exception as e:
                        print(f"{Fore.RED}❌ Failed to navigate back: {e}{Style.RESET_ALL}")
                        logger.error(f"Navigation back error: {e}")

                selector = f"{chat_list_selector}:nth-child({i}) > div.c-ripple"
                try:
                    element = await self.page.wait_for_selector(selector, timeout=5000, state='visible')
                    if element:
                        parent = await element.query_selector('xpath=..')
                        chat_title = (await parent.text_content() or "").strip()
                        if chat_title:
                            print(f"{Fore.YELLOW}Found chat item {i}: '{chat_title}'{Style.RESET_ALL}")
                            for admin_title in self.admin_titles:
                                print(f"{Fore.YELLOW}Comparing '{chat_title}' with admin title '{admin_title}'{Style.RESET_ALL}")
                                if title_similarity(chat_title, admin_title):
                                    print(f"{Fore.GREEN}✅ Match found (similarity >= 70%){Style.RESET_ALL}")
                                    await element.click()
                                    print(f"{Fore.GREEN}✅ Selected channel: {chat_title}{Style.RESET_ALL}")
                                    await self.wait_with_command_check(2)
                                    channel = next(ch for ch in self.admin_channels if title_similarity(ch['title'], chat_title))
                                    if await self.verify_channel(channel):
                                        await self.parse_channel_invites(channel)
                                    break
                                else:
                                    print(f"{Fore.RED}❌ No match (similarity < 70%){Style.RESET_ALL}")
                except Exception as e:
                    print(f"{Fore.YELLOW}⚠️ No more chat items or error at index {i}: {e}{Style.RESET_ALL}")
                    break
                await self.page.evaluate("window.scrollBy(0, 500)")
                await self.wait_with_command_check(1)
            print(f"{Fore.GREEN}✅ Finished iterating chat list{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Error in chat list iteration: {e}{Style.RESET_ALL}")
            logger.error(f"Error in chat list iteration: {e}")

    async def parse_channel_invites(self, channel: dict):
        if any(ch.name == channel['title'] for ch in self.channels_data):
            print(f"{Fore.YELLOW}⚠️ Skipping duplicate channel: {channel['title']}{Style.RESET_ALL}")
            return

        channel_data = ChannelData(
            name=channel['title'],
            username=channel['username'],
            total_subscribers=channel['participants_count'],
            invite_links=[],
            timestamp=datetime.now().isoformat()
        )
        try:
            print(f"{Fore.CYAN}🔍 Starting to parse channel: {channel['title']}{Style.RESET_ALL}")

            # Click on channel name to open it
            for selector in self.SELECTORS['channel_name']:
                if await self._handle_click_command(selector):
                    print(f"{Fore.GREEN}✅ Opened channel: {channel['title']}{Style.RESET_ALL}")
                    break
            else:
                print(f"{Fore.RED}❌ Could not open channel: {channel['title']}{Style.RESET_ALL}")
                return
            if self.paused or self.should_exit:
                return

            # Click edit button
            for selector in self.SELECTORS['edit_button']:
                if await self._handle_click_command(selector):
                    print(f"{Fore.GREEN}✅ Opened edit menu{Style.RESET_ALL}")
                    break
            else:
                print(f"{Fore.RED}❌ Could not open edit menu{Style.RESET_ALL}")
                return
            if self.paused or self.should_exit:
                return

            # Click invite links button
            for selector in self.SELECTORS['invite_links_button']:
                if await self._handle_click_command(selector):
                    print(f"{Fore.GREEN}✅ Opened invite links section{Style.RESET_ALL}")
                    break
            else:
                print(f"{Fore.RED}❌ Could not open invite links section{Style.RESET_ALL}")
                return
            if self.paused or self.should_exit:
                return

            # Find all joined links
            joined_links = await self.page.query_selector_all(self.SELECTORS['joined_links'][0])
            print(f"{Fore.CYAN}📎 Found {len(joined_links)} joined links{Style.RESET_ALL}")

            invite_links = []
            for idx, link in enumerate(joined_links):
                try:
                    print(f"{Fore.CYAN}📎 Processing link {idx + 1}/{len(joined_links)}{Style.RESET_ALL}")

                    joined_text = await link.text_content()
                    if "joined" in joined_text.lower():
                        print(f"{Fore.GREEN}✅ Clicking on joined link{Style.RESET_ALL}")
                        await link.click()
                        await self.wait_with_command_check(DELAYS['after_click'])

                        # Get joined count
                        joined_count = 0
                        for selector in self.SELECTORS['joined_count']:
                            element = await self.page.query_selector(selector)
                            if element:
                                text = await element.text_content()
                                print(f"{Fore.YELLOW}📊 Raw count text: '{text}'{Style.RESET_ALL}")
                                try:
                                    joined_count = int(text.split()[0])
                                    print(f"{Fore.GREEN}✅ Parsed count: {joined_count}{Style.RESET_ALL}")
                                    break
                                except ValueError:
                                    continue

                        # Get link name
                        link_name = ""
                        for selector in self.SELECTORS['link_name']:
                            element = await self.page.query_selector(selector)
                            if element:
                                link_name = (await element.text_content() or "").strip()
                                print(f"{Fore.GREEN}🔗 Link URL: {link_name}{Style.RESET_ALL}")
                                break

                        # Get users
                        users = []
                        user_elements = await self.page.query_selector_all(self.SELECTORS['users'][0])
                        print(f"{Fore.CYAN}👥 Found {len(user_elements)} user elements{Style.RESET_ALL}")

                        for user_elem in user_elements:
                            username = await user_elem.get_attribute('data-username') or ""
                            name = (await user_elem.text_content() or "").strip()
                            users.append(Subscriber(username=username, name=name))
                            print(f"  👤 User: {name} (@{username})")

                        invite_links.append(InviteLink(url=link_name, subscribers_count=joined_count, subscribers=users))
                        print(f"{Fore.GREEN}✅ Added invite link: {link_name} with {joined_count} subscribers{Style.RESET_ALL}")

                        # Go back to links list
                        for selector in self.SELECTORS['back_link']:
                            if await self._handle_click_command(selector):
                                print(f"{Fore.GREEN}✅ Returned to links list{Style.RESET_ALL}")
                                break
                except Exception as e:
                    print(f"{Fore.RED}❌ Error processing invite link {idx + 1}: {e}{Style.RESET_ALL}")
                    logger.error(f"Error processing invite link {idx + 1}: {e}")

            channel_data.invite_links = invite_links
            print(f"{Fore.GREEN}✅ Parsed channel {channel['title']}: {len(invite_links)} invite links{Style.RESET_ALL}")
            for link in invite_links:
                print(f"  🔗 Link: {link.url}, Joined: {link.subscribers_count}, Users: {len(link.subscribers)}")

            # Go back to invites section
            for selector in self.SELECTORS['back_invites']:
                if await self._handle_click_command(selector):
                    break

            # Go back to edit menu
            for selector in self.SELECTORS['back_edit']:
                if await self._handle_click_command(selector):
                    break

        except Exception as e:
            channel_data.error = str(e)
            print(f"{Fore.RED}❌ Error parsing channel {channel['title']}: {e}{Style.RESET_ALL}")
            logger.error(f"Error parsing channel {channel['title']}: {e}")
        finally:
            self.channels_data.append(channel_data)

    async def wait_for_telegram_loaded(self, timeout=120):
        print(f"{Fore.YELLOW}⏳ Waiting for Telegram Web to load...{Style.RESET_ALL}")
        start_time = datetime.now()
        selectors_to_check = ['.chatlist', '.Page', 'body', '#root', '#telegram-web-container']
        while (datetime.now() - start_time).total_seconds() < timeout:
            if self.should_exit:
                return False
            if await self.check_console_commands():
                continue
            for selector in selectors_to_check:
                try:
                    element = await self.page.query_selector(selector)
                    if element:
                        print(f"{Fore.GREEN}✅ Found element: {selector}{Style.RESET_ALL}")
                        return True
                except Exception as e:
                    logger.debug(f"Selector {selector} not found: {e}")
            try:
                title = await self.page.title()
                if title and 'Telegram' in title:
                    print(f"{Fore.GREEN}✅ Telegram page loaded: {title}{Style.RESET_ALL}")
                    return True
            except Exception as e:
                logger.debug(f"Title check failed: {e}")
            await asyncio.sleep(2)
        print(f"{Fore.RED}❌ Failed to load Telegram Web after {timeout} seconds{Style.RESET_ALL}")
        return False

    async def run_parser(self):
        async with async_playwright() as p:
            try:
                self.context = await p.chromium.launch_persistent_context(
                    user_data_dir=str(self.session_dir),
                    headless=self.headless,
                    viewport={'width': 1280, 'height': 720},
                    ignore_https_errors=True,
                    timeout=120000
                )
                self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
                self.page.set_default_timeout(60000)

                if self.interactive:
                    self.console.start(self)
                    print(f"{Fore.GREEN}🚀 Real-time console activated{Style.RESET_ALL}")

                await self.client.start(phone=lambda: PHONE)
                if await self.client.is_user_authorized():
                    logger.info("✅ Using existing Telethon session")
                me = await self.client.get_me()
                print(f"👤 Userbot: {me.first_name} (@{me.username or 'no_username'})")

                await self.get_admin_channels()

                for attempt in range(3):
                    try:
                        print(f"{Fore.YELLOW}🌐 Loading Telegram Web (Attempt {attempt + 1}/3)...{Style.RESET_ALL}")
                        await self.page.goto('https://web.telegram.org/k/', timeout=120000, wait_until='domcontentloaded')
                        if await self.wait_for_telegram_loaded():
                            break
                    except Exception as e:
                        print(f"{Fore.RED}❌ Load error: {e}{Style.RESET_ALL}")
                        logger.error(f"Load error: {e}")
                        if attempt < 2:
                            await self.wait_with_command_check(5)
                else:
                    print(f"{Fore.RED}❌ Failed to load Telegram Web after 3 attempts{Style.RESET_ALL}")
                    return

                await self.select_channel_from_list()

            except Exception as e:
                print(f"{Fore.RED}❌ Critical error: {e}{Style.RESET_ALL}")
                logger.error(f"Critical error: {e}")
            finally:
                if self.interactive and hasattr(self, 'console'):
                    self.console.stop()
                if self.context:
                    await self.context.close()
                if self.client.is_connected():
                    await self.client.disconnect()

    async def save_results(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.results_dir / f"admin_channels_{timestamp}.json"
        data = {
            'parsed_at': datetime.now().isoformat(),
            'total_channels': len(self.channels_data),
            'channels': [asdict(channel) for channel in self.channels_data]
        }
        try:
            with filename.open('w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"{Fore.GREEN}💾 Saved results to {filename}{Style.RESET_ALL}")
            total_subs = sum(channel.total_subscribers for channel in self.channels_data if not channel.error)
            print(f"{Fore.CYAN}📊 Parsed {len(self.channels_data)} channels, {total_subs} subscribers{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Save error: {e}{Style.RESET_ALL}")
            logger.error(f"Save error: {e}")

    async def run(self):
        print(f"{Fore.CYAN}💾 Using session from: {self.session_dir}{Style.RESET_ALL}")
        await self.run_parser()
        if not self.should_exit:
            await self.save_results()


async def main():
    import argparse
    arg_parser = argparse.ArgumentParser(description='Telegram admin channel parser')
    arg_parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    arg_parser.add_argument('--no-interactive', action='store_true', help='Disable interactive mode')
    args = arg_parser.parse_args()

    print(f"{Fore.CYAN}🚀 Starting real-time parser...{Style.RESET_ALL}")
    parser = TelegramAdminParser(headless=args.headless, interactive=not args.no_interactive)
    try:
        await parser.run()
        print(f"{Fore.GREEN}✅ Completed!{Style.RESET_ALL}")
    except KeyboardInterrupt:
        print(f"{Fore.YELLOW}⚠️ Interrupted by user{Style.RESET_ALL}")
    except Exception as e:
        print(f"{Fore.RED}❌ Unexpected error: {e}{Style.RESET_ALL}")


if __name__ == "__main__":
    asyncio.run(main())
