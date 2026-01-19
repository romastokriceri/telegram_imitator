import asyncio
import json
import logging
import threading
import queue
import random
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict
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
class RecentEvent:
    event_type: str  # 'join', 'leave', 'message', 'invite_used', etc.
    user_id: Optional[int] = None
    username: Optional[str] = None
    name: Optional[str] = None
    timestamp: str = ""
    channel_id: Optional[int] = None
    channel_username: Optional[str] = None
    message_text: Optional[str] = None
    invite_link: Optional[str] = None


@dataclass
class ChannelEvents:
    channel_name: str
    channel_username: Optional[str] = None
    events: List[RecentEvent] = None
    last_parsed: str = ""

    def __post_init__(self):
        if self.events is None:
            self.events = []


class BackgroundRecentEventsParser:
    SELECTORS = {
        'chat_list': ['#folders-container > div > div.chatlist-top.has-contacts > ul > a > div.c-ripple'],
        'channel_name': [
            '#column-center > div.chats-container.tabs-container > div > div.sidebar-header.topbar.has-avatar.is-pinned-message-shown > div.chat-info-container > div.chat-info > div > div.content > div.top > div > span',
            '.chat-title'
        ],
        'recent_button': [
            '#column-center > div.chats-container.tabs-container > div > div.sidebar-header.topbar.has-avatar.is-pinned-message-shown > div.sidebar-header > div.transition-item.active > button > div',
            'button:has-text("Recent")',
            '.btn-icon-recent'
        ],
        'event_items': [
            '#column-center > div.chats-container.tabs-container > div > div.tabs-tab.chatlist-container > div > div.chatlist > ul > a',
            '.chatlist > ul > a'
        ],
        'event_text': [
            '.c-ripple > div > div > div > div > span',
            '.chat-title'
        ],
        'event_time': [
            '.c-ripple > div > div > div > div > time',
            '.chat-date'
        ],
        'back_button': [
            '#column-center > div > div.sidebar-header > button.back-button',
            '.back-button'
        ]
    }

    def __init__(self, headless: bool = True, check_interval: int = 300):  # 5 minutes default
        self.headless = headless
        self.check_interval = check_interval
        self.client = TelegramClient('telegram_session', API_ID, API_HASH)
        self.results_dir = Path("recent_events_results")
        self.results_dir.mkdir(exist_ok=True)
        self.session_dir = Path("telegram_web_session")
        self.session_dir.mkdir(exist_ok=True)
        self.channels_events = []
        self.admin_channels = []
        self.admin_titles = []
        self.should_stop = False
        self.page: Optional[Page] = None
        self.context = None
        self.running = False

    async def get_admin_channels(self):
        print(f"{Fore.YELLOW}🔍 Fetching admin channels for recent events...{Style.RESET_ALL}")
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
            self.admin_titles = [channel['title'] for channel in self.admin_channels]
        except Exception as e:
            print(f"{Fore.RED}❌ Error fetching admin channels: {e}{Style.RESET_ALL}")
            logger.error(f"Error fetching admin channels: {e}")

    async def wait_for_telegram_loaded(self, timeout=120):
        print(f"{Fore.YELLOW}⏳ Waiting for Telegram Web to load...{Style.RESET_ALL}")
        start_time = datetime.now()
        selectors_to_check = ['.chatlist', '.Page', 'body', '#root', '#telegram-web-container']
        while (datetime.now() - start_time).total_seconds() < timeout:
            if self.should_stop:
                return False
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

    async def select_channel_from_list(self, channel_title: str):
        print(f"{Fore.YELLOW}🔍 Looking for channel: {channel_title}{Style.RESET_ALL}")
        try:
            import difflib
            def title_similarity(title1, title2):
                normalized1 = ''.join(c.lower() for c in title1 if c.isalpha())
                normalized2 = ''.join(c.lower() for c in title2 if c.isalpha())
                similarity = difflib.SequenceMatcher(None, normalized1, normalized2).ratio()
                return similarity >= 0.7

            chat_list_selector = '#folders-container > div > div.chatlist-top.has-contacts > ul > a'
            for i in range(1, 50):  # Check first 50 items
                selector = f"{chat_list_selector}:nth-child({i}) > div.c-ripple"
                try:
                    element = await self.page.wait_for_selector(selector, timeout=2000, state='visible')
                    if element:
                        parent = await element.query_selector('xpath=..')
                        chat_title = (await parent.text_content() or "").strip()
                        if chat_title:
                            print(f"{Fore.YELLOW}Found chat item {i}: '{chat_title}'{Style.RESET_ALL}")
                            if title_similarity(chat_title, channel_title):
                                print(f"{Fore.GREEN}✅ Match found for {channel_title}{Style.RESET_ALL}")
                                await element.click()
                                await asyncio.sleep(2)
                                return True
                except Exception as e:
                    print(f"{Fore.YELLOW}⚠️ No more chat items or error at index {i}: {e}{Style.RESET_ALL}")
                    break
                await self.page.evaluate("window.scrollBy(0, 200)")
                await asyncio.sleep(0.5)
            print(f"{Fore.RED}❌ Channel {channel_title} not found in chat list{Style.RESET_ALL}")
            return False
        except Exception as e:
            print(f"{Fore.RED}❌ Error selecting channel {channel_title}: {e}{Style.RESET_ALL}")
            logger.error(f"Error selecting channel {channel_title}: {e}")
            return False

    async def _human_click(self, element):
        """Simulate human-like click with mouse movement and random delays"""
        try:
            # Get element bounding box
            bbox = await element.bounding_box()
            if bbox:
                # Move mouse to random position near element
                center_x = bbox['x'] + bbox['width'] / 2 + random.randint(-10, 10)
                center_y = bbox['y'] + bbox['height'] / 2 + random.randint(-5, 5)

                # Move mouse with slight randomness
                await self.page.mouse.move(center_x, center_y, steps=random.randint(5, 15))

                # Random delay before click
                await asyncio.sleep(random.uniform(1.5, 3.5))

                # Click
                await element.click()

                # Random delay after click
                await asyncio.sleep(random.uniform(0.5, 1.5))

                # Simulate scrolling
                await self.page.mouse.wheel(0, random.randint(100, 300))
                await asyncio.sleep(random.uniform(0.5, 1.0))

        except Exception as e:
            # Fallback to regular click if human simulation fails
            await element.click()
            await asyncio.sleep(random.uniform(1.0, 2.0))

    async def parse_recent_events(self, channel: dict) -> List[RecentEvent]:
        events = []
        try:
            print(f"{Fore.CYAN}🔍 Parsing recent events for: {channel['title']}{Style.RESET_ALL}")

            # Click on channel with human behavior
            if not await self.select_channel_from_list(channel['title']):
                return events

            # Click Recent button with human behavior
            recent_found = False
            for selector in self.SELECTORS['recent_button']:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=5000, state='visible')
                    if element:
                        await self._human_click(element)
                        await asyncio.sleep(random.uniform(2.0, 4.0))
                        recent_found = True
                        print(f"{Fore.GREEN}✅ Opened recent events{Style.RESET_ALL}")
                        break
                except Exception as e:
                    print(f"{Fore.YELLOW}⚠️ Recent button not found with selector {selector}: {e}{Style.RESET_ALL}")

            if not recent_found:
                print(f"{Fore.RED}❌ Could not open recent events for {channel['title']}{Style.RESET_ALL}")
                return events

            # Parse events with human-like delays
            await asyncio.sleep(random.uniform(3.0, 5.0))  # Wait for events to load

            event_elements = await self.page.query_selector_all(self.SELECTORS['event_items'][0])
            print(f"{Fore.CYAN}📋 Found {len(event_elements)} recent event items{Style.RESET_ALL}")

            for i, event_elem in enumerate(event_elements[:20]):  # Parse first 20 events
                try:
                    # Get event text
                    event_text = ""
                    for selector in self.SELECTORS['event_text']:
                        text_elem = await event_elem.query_selector(selector)
                        if text_elem:
                            event_text = (await text_elem.text_content() or "").strip()
                            break

                    # Get event time
                    event_time = ""
                    for selector in self.SELECTORS['event_time']:
                        time_elem = await event_elem.query_selector(selector)
                        if time_elem:
                            event_time = (await time_elem.text_content() or "").strip()
                            break

                    if event_text:
                        # Parse event type and details
                        event = self._parse_event_text(event_text, event_time, channel)
                        if event:
                            events.append(event)
                            print(f"  📝 Event {i+1}: {event.event_type} - {event.name or 'Unknown'}")

                    # Random delay between parsing events
                    await asyncio.sleep(random.uniform(0.5, 1.5))

                except Exception as e:
                    print(f"{Fore.RED}❌ Error parsing event {i+1}: {e}{Style.RESET_ALL}")

            # Go back with human behavior
            try:
                for selector in self.SELECTORS['back_button']:
                    back_elem = await self.page.query_selector(selector)
                    if back_elem:
                        await self._human_click(back_elem)
                        await asyncio.sleep(random.uniform(1.0, 2.0))
                        break
            except Exception as e:
                print(f"{Fore.YELLOW}⚠️ Error going back: {e}{Style.RESET_ALL}")

            return events
        except Exception as e:
            print(f"{Fore.RED}❌ Error in parse_recent_events: {e}{Style.RESET_ALL}")
            return events

    def _parse_event_text(self, text: str, time_str: str, channel: dict) -> Optional[RecentEvent]:
        """Parse event text to extract event type and user info"""
        text_lower = text.lower()
        timestamp = datetime.now().isoformat()

        # Join events
        if 'joined' in text_lower and 'via' in text_lower:
            # "User joined via invite link"
            parts = text.split(' joined via ')
            if len(parts) == 2:
                name = parts[0].strip()
                invite_info = parts[1].strip()
                return RecentEvent(
                    event_type='join',
                    name=name,
                    timestamp=timestamp,
                    channel_id=channel.get('id'),
                    channel_username=channel.get('username'),
                    invite_link=invite_info
                )

        # Simple join events
        elif 'joined' in text_lower:
            # "User joined the group"
            name = text.replace('joined the group', '').replace('joined', '').strip()
            return RecentEvent(
                event_type='join',
                name=name,
                timestamp=timestamp,
                channel_id=channel.get('id'),
                channel_username=channel.get('username')
            )

        # Leave events
        elif 'left' in text_lower:
            # "User left the group"
            name = text.replace('left the group', '').replace('left', '').strip()
            return RecentEvent(
                event_type='leave',
                name=name,
                timestamp=timestamp,
                channel_id=channel.get('id'),
                channel_username=channel.get('username')
            )

        # Message events (if it's a message)
        elif len(text) > 0 and not any(keyword in text_lower for keyword in ['joined', 'left', 'via']):
            # This might be a message
            return RecentEvent(
                event_type='message',
                message_text=text,
                timestamp=timestamp,
                channel_id=channel.get('id'),
                channel_username=channel.get('username')
            )

        return None

    async def run_background_parsing(self):
        """Main background parsing loop"""
        print(f"{Fore.CYAN}🚀 Starting background recent events parser...{Style.RESET_ALL}")
        self.running = True

        async with async_playwright() as p:
            try:
                self.context = await p.chromium.launch_persistent_context(
                    user_data_dir=str(self.session_dir),
                    headless=self.headless,
                    viewport={'width': 1280, 'height': 720},
                    ignore_https_errors=True,
                    timeout=120000,
                    args=['--disable-blink-features=AutomationControlled']
                )
                self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
                self.page.set_default_timeout(60000)



                await self.client.start(phone=lambda: PHONE)
                if await self.client.is_user_authorized():
                    logger.info("✅ Using existing Telethon session")
                me = await self.client.get_me()
                print(f"👤 Userbot: {me.first_name} (@{me.username or 'no_username'})")

                await self.get_admin_channels()

                while not self.should_stop and self.admin_channels:
                    print(f"{Fore.CYAN}🔄 Starting new parsing cycle...{Style.RESET_ALL}")

                    for channel in self.admin_channels:
                        if self.should_stop:
                            break

                        try:
                            # Check if we already have events for this channel
                            existing_channel = next((ch for ch in self.channels_events if ch.channel_name == channel['title']), None)
                            if not existing_channel:
                                existing_channel = ChannelEvents(
                                    channel_name=channel['title'],
                                    channel_username=channel['username']
                                )
                                self.channels_events.append(existing_channel)

                            # Parse recent events
                            new_events = await self.parse_recent_events(channel)

                            # Add new events
                            for event in new_events:
                                # Check if event is not duplicate (simple check by timestamp and type)
                                is_duplicate = any(
                                    existing.timestamp == event.timestamp and existing.event_type == event.event_type
                                    for existing in existing_channel.events
                                )
                                if not is_duplicate:
                                    existing_channel.events.append(event)
                                    print(f"{Fore.GREEN}➕ New event: {event.event_type} in {channel['title']}{Style.RESET_ALL}")

                            existing_channel.last_parsed = datetime.now().isoformat()

                        except Exception as e:
                            print(f"{Fore.RED}❌ Error processing channel {channel['title']}: {e}{Style.RESET_ALL}")
                            logger.error(f"Error processing channel {channel['title']}: {e}")

                    # Save results
                    await self.save_results()

                    # Wait before next cycle
                    if not self.should_stop:
                        print(f"{Fore.YELLOW}⏳ Waiting {self.check_interval} seconds before next cycle...{Style.RESET_ALL}")
                        await asyncio.sleep(self.check_interval)

            except Exception as e:
                print(f"{Fore.RED}❌ Critical error in background parser: {e}{Style.RESET_ALL}")
                logger.error(f"Critical error in background parser: {e}")
            finally:
                if self.context:
                    await self.context.close()
                if self.client.is_connected():
                    await self.client.disconnect()
                self.running = False

    async def save_results(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.results_dir / f"recent_events_{timestamp}.json"
        data = {
            'parsed_at': datetime.now().isoformat(),
            'total_channels': len(self.channels_events),
            'channels': [asdict(channel) for channel in self.channels_events]
        }
        try:
            with filename.open('w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"{Fore.GREEN}💾 Saved recent events to {filename}{Style.RESET_ALL}")
            total_events = sum(len(channel.events) for channel in self.channels_events)
            print(f"{Fore.CYAN}📊 Total events across {len(self.channels_events)} channels: {total_events}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Save error: {e}{Style.RESET_ALL}")
            logger.error(f"Save error: {e}")

    def start_background_parsing(self):
        """Start background parsing in a separate thread"""
        if self.running:
            print(f"{Fore.YELLOW}⚠️ Parser is already running{Style.RESET_ALL}")
            return

        self.parsing_thread = threading.Thread(target=self._run_async_parsing, daemon=True)
        self.parsing_thread.start()
        print(f"{Fore.GREEN}🚀 Background recent events parser started{Style.RESET_ALL}")

    def _run_async_parsing(self):
        """Run async parsing in thread"""
        asyncio.run(self.run_background_parsing())

    def stop_background_parsing(self):
        """Stop background parsing"""
        self.should_stop = True
        print(f"{Fore.YELLOW}🛑 Stopping background parser...{Style.RESET_ALL}")

    async def run_once(self):
        """Run parsing once and exit"""
        print(f"{Fore.CYAN}🔍 Running recent events parser once...{Style.RESET_ALL}")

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

                await self.client.start(phone=lambda: PHONE)
                if await self.client.is_user_authorized():
                    logger.info("✅ Using existing Telethon session")

                await self.get_admin_channels()

                for channel in self.admin_channels:
                    try:
                        events = await self.parse_recent_events(channel)
                        channel_events = ChannelEvents(
                            channel_name=channel['title'],
                            channel_username=channel['username'],
                            events=events,
                            last_parsed=datetime.now().isoformat()
                        )
                        self.channels_events.append(channel_events)
                        print(f"{Fore.GREEN}✅ Parsed {len(events)} events for {channel['title']}{Style.RESET_ALL}")
                    except Exception as e:
                        print(f"{Fore.RED}❌ Error parsing {channel['title']}: {e}{Style.RESET_ALL}")

                await self.save_results()

            except Exception as e:
                print(f"{Fore.RED}❌ Error in single run: {e}{Style.RESET_ALL}")
                logger.error(f"Error in single run: {e}")
            finally:
                if self.context:
                    await self.context.close()
                if self.client.is_connected():
                    await self.client.disconnect()


# Setup logging
colorama.init()
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('recent_events_parser.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


async def main():
    import argparse
    arg_parser = argparse.ArgumentParser(description='Background recent events parser for Telegram channels')
    arg_parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    arg_parser.add_argument('--once', action='store_true', help='Run once and exit instead of background mode')
    arg_parser.add_argument('--interval', type=int, default=300, help='Check interval in seconds (default: 300)')
    args = arg_parser.parse_args()

    print(f"{Fore.CYAN}🚀 Starting recent events parser...{Style.RESET_ALL}")
    parser = BackgroundRecentEventsParser(headless=args.headless, check_interval=args.interval)

    try:
        if args.once:
            await parser.run_once()
            print(f"{Fore.GREEN}✅ Single run completed{Style.RESET_ALL}")
        else:
            parser.start_background_parsing()
            print(f"{Fore.GREEN}✅ Background parser started. Press Ctrl+C to stop.{Style.RESET_ALL}")

            # Keep main thread alive
            try:
                while parser.running:
                    await asyncio.sleep(1)
            except KeyboardInterrupt:
                print(f"{Fore.YELLOW}⚠️ Interrupted by user{Style.RESET_ALL}")
                parser.stop_background_parsing()

    except KeyboardInterrupt:
        print(f"{Fore.YELLOW}⚠️ Interrupted by user{Style.RESET_ALL}")
        parser.stop_background_parsing()
    except Exception as e:
        print(f"{Fore.RED}❌ Unexpected error: {e}{Style.RESET_ALL}")


