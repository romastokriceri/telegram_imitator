import asyncio
import json
import logging
import re
import threading
import sys
import queue
import select
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from playwright.async_api import async_playwright, Page, ElementHandle
from telethon import TelegramClient
from telethon.tl.functions.channels import GetAdminedPublicChannelsRequest, GetParticipantRequest, GetParticipantsRequest
from telethon.tl.functions.messages import GetDialogsRequest, ExportChatInviteRequest, GetExportedChatInvitesRequest, GetChatInviteImportersRequest
from telethon.tl.types import InputPeerEmpty, ChannelParticipantAdmin, ChannelParticipantCreator, ChannelParticipantsRecent
import colorama
from colorama import Fore, Style
from config import *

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

@dataclass
class Subscriber:
    username: str
    name: str
    join_date: str

@dataclass
class InviteLink:
    url: str
    subscribers_count: int
    subscribers: List[Subscriber]

@dataclass
class ChannelData:
    name: str
    id: int
    username: Optional[str]
    total_subscribers: int
    invite_links: List[InviteLink]
    recent_participants: List[dict]
    admin_rights: Optional[str] = None
    error: Optional[str] = None
    timestamp: str = ""

class RealTimeConsole:
    """Real-time консоль з миттєвим виконанням команд"""
    
    def __init__(self):
        self.command_queue = queue.Queue(maxsize=1)
        self.new_command_event = asyncio.Event()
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
        print(f"\n{Fore.YELLOW}🎮 REAL-TIME КОНСОЛЬ АКТИВНА{Style.RESET_ALL}")
        print(f"{Fore.CYAN}Доступні команди:{Style.RESET_ALL}")
        print(f"  {Fore.GREEN}click <selector>{Style.RESET_ALL} - натиснути на елемент")
        print(f"  {Fore.GREEN}find <selector>{Style.RESET_ALL} - знайти елемент (без кліку)")
        print(f"  {Fore.GREEN}text <selector>{Style.RESET_ALL} - отримати текст елемента")
        print(f"  {Fore.GREEN}wait <selector>{Style.RESET_ALL} - чекати появи елемента")
        print(f"  {Fore.GREEN}goto <url>{Style.RESET_ALL} - перейти на URL")
        print(f"  {Fore.GREEN}back{Style.RESET_ALL} - повернутися назад")
        print(f"  {Fore.GREEN}reload{Style.RESET_ALL} - перезавантажити сторінку")
        print(f"  {Fore.GREEN}screenshot{Style.RESET_ALL} - зробити скріншот")
        print(f"  {Fore.GREEN}debug{Style.RESET_ALL} - показати всі елементи на сторінці")
        print(f"  {Fore.GREEN}pause{Style.RESET_ALL} - призупинити автопарсинг")
        print(f"  {Fore.GREEN}resume{Style.RESET_ALL} - відновити автопарсинг")
        print(f"  {Fore.GREEN}status{Style.RESET_ALL} - статус парсера")
        print(f"  {Fore.GREEN}help{Style.RESET_ALL} - показати довідку")
        print(f"  {Fore.GREEN}exit{Style.RESET_ALL} - вийти з програми")
        print(f"{Fore.YELLOW}Введіть команди (реакція миттєва):{Style.RESET_ALL}\n")
        
        while self.running:
            try:
                command = input(f"{Fore.MAGENTA}parser> {Style.RESET_ALL}").strip()
                if command:
                    if command.lower() == 'exit':
                        print(f"{Fore.RED}👋 Завершення програми...{Style.RESET_ALL}")
                        self.running = False
                        if self.parser_ref:
                            self.parser_ref.should_exit = True
                        break
                    elif command.lower() == 'help':
                        self._show_help()
                    else:
                        if self.command_queue.full():
                            try:
                                self.command_queue.get_nowait()
                            except queue.Empty:
                                pass
                        self.command_queue.put_nowait(command)
                        self.new_command_event.set()
                        print(f"{Fore.GREEN}⚡ Команда прийнята: {command}{Style.RESET_ALL}")
            except (EOFError, KeyboardInterrupt):
                print(f"\n{Fore.RED}👋 Завершення консолі...{Style.RESET_ALL}")
                break
                
    def _show_help(self):
        print(f"\n{Fore.CYAN}📖 ДОВІДКА ПО КОМАНДАХ:{Style.RESET_ALL}")
        print(f"  {Fore.GREEN}click .btn-edit{Style.RESET_ALL} - клацнути кнопку редагування")
        print(f"  {Fore.GREEN}find .chat-title{Style.RESET_ALL} - знайти заголовок чату")
        print(f"  {Fore.GREEN}text .subscribers-count{Style.RESET_ALL} - отримати кількість підписників")
        print(f"  {Fore.GREEN}wait .sidebar-header{Style.RESET_ALL} - чекати появи сайдбара")
        print(f"  {Fore.GREEN}goto https://web.telegram.org/k/{Style.RESET_ALL} - відкрити Telegram Web")
        print(f"  {Fore.GREEN}screenshot{Style.RESET_ALL} - зробити скріншот поточної сторінки")
        print(f"  {Fore.GREEN}debug{Style.RESET_ALL} - показати структуру DOM")
        print()
        
    async def get_command(self):
        try:
            command = self.command_queue.get_nowait()
            if self.command_queue.empty():
                self.new_command_event.clear()
            return command
        except queue.Empty:
            self.new_command_event.clear()
            return None

class AutomatedParser:
    """Автоматизований парсер з попередньо заданими командами"""
    
    def __init__(self, parser_ref):
        self.parser = parser_ref
        self.auto_commands = []
        self.current_command_index = 0
        self.is_running = False
        
    def load_commands_from_log(self):
        """Завантажуємо команди з твого логу"""
        commands = [
            "click #folders-container > div > div.chatlist-top.has-contacts > ul > a:nth-child(1)",
            "click #column-center > div.chats-container.tabs-container > div > div.sidebar-header.topbar.has-avatar.is-pinned-message-shown > div.chat-info-container > div.chat-info > div > div.content",
            "click #column-right > div > div > div.sidebar-header > div > div.transition-item.active > button > div",
            "click #column-right > div > div.tabs-tab.sidebar-slider-item.scrollable-y-bordered.edit-peer-container.edit-group-container.active.scrolled-end > div.sidebar-content > div > div:nth-child(3) > div.sidebar-left-section > div > div:nth-child(1) > div.c-ripple",
            "click #column-right > div > div.tabs-tab.sidebar-slider-item.scrollable-y-bordered.chat-folders-container.chat-discussion-container.active.scrolled-start > div.sidebar-content > div > div:nth-child(5) > div.sidebar-left-section > div:nth-child(3) > div:nth-child(1) > div.c-ripple",
            "click #column-right > div > div.tabs-tab.sidebar-slider-item.scrollable-y-bordered.chat-folders-container.chat-discussion-container.active > div.sidebar-content > div > div:nth-child(5) > div.sidebar-left-section > div:nth-child(3) > div:nth-child(13) > div.c-ripple",
            "text #column-right > div > div.tabs-tab.sidebar-slider-item.scrolled-start.scrolled-end.scrollable-y-bordered.active > div.selector.selector-round.selector-right > div > div > div.sidebar-left-section-container.selector-list-section-container > div > div:nth-child(2) > div > span",
            "text #column-right > div > div.tabs-tab.sidebar-slider-item.scrolled-start.scrolled-end.scrollable-y-bordered.active > div.selector.selector-round.selector-right > div > div > div:nth-child(3) > div > div > div.invite-link-container > div > div.c-ripple",
            "text #column-right > div > div.tabs-tab.sidebar-slider-item.scrolled-start.scrolled-end.scrollable-y-bordered.active > div.selector.selector-round.selector-right > div > div > div.sidebar-left-section-container.selector-list-section-container > div > div.sidebar-left-section-content.selector-list-section-content > ul > a:nth-child(1) > div.row-row.row-title-row.dialog-title",
            "text #column-right > div > div.tabs-tab.sidebar-slider-item.scrolled-start.scrolled-end.scrollable-y-bordered.active > div.sidebar-header > div",
            "text #column-right > div > div.tabs-tab.sidebar-slider-item.scrolled-start.scrolled-end.scrollable-y-bordered.active > div.selector.selector-round.selector-right > div > div > div.sidebar-left-section-container.selector-list-section-container > div > div.sidebar-left-section-content.selector-list-section-content > ul > a:nth-child(2) > div.row-row.row-title-row.dialog-title"
        ]
        return commands
    
    def add_custom_commands(self, additional_commands):
        """Додаємо додаткові команди"""
        self.auto_commands.extend(additional_commands)
    
    async def run_automated_sequence(self):
        """Запускаємо автоматичну послідовність команд"""
        if not self.auto_commands:
            self.auto_commands = self.load_commands_from_log()
            
        self.is_running = True
        self.current_command_index = 0
        
        print(f"{Fore.CYAN}🤖 Запуск автоматичної послідовності з {len(self.auto_commands)} команд...{Style.RESET_ALL}")
        
        for i, command in enumerate(self.auto_commands):
            if self.parser.should_exit or not self.is_running:
                break
                
            self.current_command_index = i
            print(f"{Fore.BLUE}📋 Команда {i+1}/{len(self.auto_commands)}: {command}{Style.RESET_ALL}")
            
            try:
                await self.parser.execute_console_command(command)
                # Затримка між командами для стабільності
                await asyncio.sleep(2)
            except Exception as e:
                print(f"{Fore.RED}❌ Помилка виконання команди {i+1}: {e}{Style.RESET_ALL}")
                # Продовжуємо наступну команду навіть при помилці
                continue
                
        print(f"{Fore.GREEN}✅ Автоматична послідовність завершена!{Style.RESET_ALL}")
        self.is_running = False
    
    def stop_automation(self):
        """Зупиняємо автоматизацію"""
        self.is_running = False

class TelegramAdminParser:
    """Парсер admin каналів з real-time консоллю та автоматизацією"""
    
    SELECTORS = {
        'edit_button': [
            '#column-right > div > div > div.sidebar-header > div > div.transition-item.active > button',
            'button:has-text("Edit")',
            'button:has-text("Редагувати")',
            '.btn-edit',
            '.edit-button',
            'button.i-edit',
            '.sidebar-tools-button',
            'button[aria-label="Edit"]',
            '.icon-edit',
            'div[data-action="edit"]'
        ],
        'channel_item': [
            '.row.no-wrap.row-with-padding.row-clickable.hover-effect.rp.chatlist-chat.chatlist-chat-bigger.row-big',
            '.row.no-wrap.row-with-padding.row-clickable.hover-effect.rp.chatlist-chat.chatlist-chat-bigger.row-big.is-muted',
            '.row.no-wrap.row-with-padding.row-clickable.hover-effect.rp.chatlist-chat.chatlist-chat-bigger.row-big._Item_5idej_1',
            '.chatlist-chat',
            '.row-clickable'
        ],
        'channel_name': [
            '.sidebar-header.topbar.has-avatar.is-pinned-message-shown .chat-info div',
            '.sidebar-header.topbar.has-avatar .chat-info div',
            '.chat-title',
            '.title',
            'div.content'
        ],
        'subscribers_count': [
            'span:has-text("subscribers")',
            'span:has-text("підписників")',
            '.dialog-subtitle-span.dialog-subtitle-span-overflow'
        ],
        'invite_links_button': [
            'div:has-text("Invite links")',
            'div:has-text("Запросити посилання")'
        ],
        'pinned_message': [
            '.pinned-message.pinned-container',
            '.pinned-container-wrapper.pinned-message-wrapper.rp'
        ],
        'menu_overlay': [
            '.btn-menu-overlay',
            '.btn-menu.bottom-right.active.was-open',
            '.btn-menu-item.rp-overflow'
        ],
        'side_menu': [
            '#column-right > div > div',
            '.sidebar-header',
            '.chat-info-container'
        ]
    }
    
    TARGET_CHANNELS = [
        {
            "id": 2406221017,
            "title": "ALT.KOД [Vladimyr]",
            "username": "xnndndndjjdd",
            "participants_count": 8
        },
        {
            "id": 2797005982,
            "title": "TEST_API_FRIEND_ONLY",
            "username": None,
            "participants_count": 3
        },
        {
            "id": 3069516237,
            "title": "Test Analytics",
            "username": "test_analytics_1232",
            "participants_count": 4
        }
    ]
    
    def __init__(self, headless: bool = False, interactive: bool = True, auto_mode: bool = True):
        self.headless = headless
        self.interactive = interactive
        self.auto_mode = auto_mode
        self.client = TelegramClient('telegram_session', API_ID, API_HASH)
        self.results_dir = Path("fixed_results")
        self.results_dir.mkdir(exist_ok=True)
        self.session_dir = Path("telegram_web_session")
        self.session_dir.mkdir(exist_ok=True)
        self.channels_data = []
        self.should_exit = False
        self.paused = False
        self.page = None
        self.context = None
        
        if self.interactive:
            self.console = RealTimeConsole()
        
        if self.auto_mode:
            self.automator = AutomatedParser(self)
    
    async def check_console_commands(self):
        if not self.interactive or not hasattr(self, 'console'):
            return
            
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
                break
            if await self.check_console_commands():
                return True
            await asyncio.sleep(step)
        
        return False
    
    async def execute_console_command(self, command: str) -> bool:
        if not self.page:
            print(f"{Fore.RED}❌ Сторінка ще не завантажена{Style.RESET_ALL}")
            return False
            
        try:
            parts = command.split(' ', 1)
            cmd = parts[0].lower()
            
            if cmd == 'click' and len(parts) > 1:
                selector = parts[1]
                await self._handle_click_command(selector)
                
            elif cmd == 'find' and len(parts) > 1:
                selector = parts[1]
                await self._handle_find_command(selector)
                
            elif cmd == 'text' and len(parts) > 1:
                selector = parts[1]
                await self._handle_text_command(selector)
                
            elif cmd == 'wait' and len(parts) > 1:
                selector = parts[1]
                await self._handle_wait_command(selector)
                
            elif cmd == 'goto' and len(parts) > 1:
                url = parts[1]
                await self._handle_goto_command(url)
                
            elif cmd == 'back':
                await self._handle_back_command()
                
            elif cmd == 'reload':
                await self._handle_reload_command()
                
            elif cmd == 'screenshot':
                await self._handle_screenshot_command()
                
            elif cmd == 'debug':
                await self._handle_debug_command()
                
            elif cmd == 'pause':
                self.paused = True
                print(f"{Fore.YELLOW}⏸️ Автопарсинг призупинено{Style.RESET_ALL}")
                
            elif cmd == 'resume':
                self.paused = False
                print(f"{Fore.GREEN}▶️ Автопарсинг відновлено{Style.RESET_ALL}")
                
            elif cmd == 'status':
                await self._handle_status_command()
                
            elif cmd == 'auto_start':
                if hasattr(self, 'automator'):
                    await self.automator.run_automated_sequence()
                else:
                    print(f"{Fore.RED}❌ Автоматизація не доступна{Style.RESET_ALL}")
                
            elif cmd == 'auto_stop':
                if hasattr(self, 'automator'):
                    self.automator.stop_automation()
                    print(f"{Fore.YELLOW}⏹️ Автоматизація зупинена{Style.RESET_ALL}")
                else:
                    print(f"{Fore.RED}❌ Автоматизація не доступна{Style.RESET_ALL}")
                
            else:
                print(f"{Fore.RED}❌ Невідома команда: {command}{Style.RESET_ALL}")
                
        except Exception as e:
            print(f"{Fore.RED}❌ Помилка виконання команди '{command}': {e}{Style.RESET_ALL}")
            logger.error(f"Command execution error: {e}")
            
        return True
    
    async def _handle_click_command(self, selector: str):
        try:
            print(f"{Fore.YELLOW}🖱️ Клікаємо: {selector}{Style.RESET_ALL}")
            element = await self.page.wait_for_selector(selector, timeout=10000, state='visible')
            if element:
                await element.click()
                print(f"{Fore.GREEN}✅ Успішно клацнуто: {selector}{Style.RESET_ALL}")
                await self.wait_with_command_check(1)
            else:
                print(f"{Fore.RED}❌ Елемент не знайдено: {selector}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Не вдалося клацнути {selector}: {e}{Style.RESET_ALL}")
    
    async def _handle_find_command(self, selector: str):
        try:
            elements = await self.page.query_selector_all(selector)
            if elements:
                print(f"{Fore.GREEN}✅ Знайдено {len(elements)} елементів:{Style.RESET_ALL}")
                for i, element in enumerate(elements[:10]):
                    try:
                        text = (await element.text_content() or "").strip()[:100]
                        is_visible = await element.is_visible()
                        print(f"  {i+1}. {'👁️' if is_visible else '👻'} {text}")
                    except:
                        print(f"  {i+1}. [помилка читання]")
            else:
                print(f"{Fore.RED}❌ Елементи не знайдені: {selector}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Помилка пошуку {selector}: {e}{Style.RESET_ALL}")
    
    async def _handle_text_command(self, selector: str):
        try:
            element = await self.page.query_selector(selector)
            if element:
                text = await element.text_content()
                is_visible = await element.is_visible()
                visibility = "видимий" if is_visible else "прихований"
                print(f"{Fore.GREEN}📝 Текст ({visibility}):{Style.RESET_ALL}")
                print(f"{Fore.CYAN}{text}{Style.RESET_ALL}")
                
                # Зберігаємо результат для подальшого аналізу
                await self._save_text_result(selector, text)
            else:
                print(f"{Fore.RED}❌ Елемент не знайдено: {selector}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Не вдалося отримати текст {selector}: {e}{Style.RESET_ALL}")
    
    async def _save_text_result(self, selector: str, text: str):
        """Зберігаємо результати текстових команд для аналізу"""
        result = {
            'selector': selector,
            'text': text,
            'timestamp': datetime.now().isoformat(),
            'url': self.page.url if self.page else ''
        }
        
        # Додаємо до загальних даних
        if 'invite' in selector.lower() or 'link' in selector.lower():
            # Це може бути інформація про запрошення
            if not hasattr(self, 'invite_data'):
                self.invite_data = []
            self.invite_data.append(result)
        elif 'people' in text.lower() or 'joined' in text.lower():
            # Це може бути кількість учасників
            if not hasattr(self, 'member_data'):
                self.member_data = []
            self.member_data.append(result)
    
    async def _handle_wait_command(self, selector: str):
        try:
            print(f"{Fore.YELLOW}⏳ Чекаємо появи елемента: {selector}{Style.RESET_ALL}")
            element = await self.page.wait_for_selector(selector, timeout=30000, state='visible')
            if element:
                print(f"{Fore.GREEN}✅ Елемент з'явився: {selector}{Style.RESET_ALL}")
            else:
                print(f"{Fore.RED}❌ Елемент не з'явився за 30 секунд: {selector}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Помилка очікування {selector}: {e}{Style.RESET_ALL}")
    
    async def _handle_goto_command(self, url: str):
        try:
            print(f"{Fore.YELLOW}🌐 Перехід на: {url}{Style.RESET_ALL}")
            await self.page.goto(url, timeout=120000, wait_until='domcontentloaded')
            print(f"{Fore.GREEN}✅ Сторінка завантажена{Style.RESET_ALL}")
            await self.wait_with_command_check(2)
        except Exception as e:
            print(f"{Fore.RED}❌ Не вдалося завантажити {url}: {e}{Style.RESET_ALL}")
    
    async def _handle_back_command(self):
        try:
            await self.page.go_back()
            print(f"{Fore.GREEN}✅ Повернулися назад{Style.RESET_ALL}")
            await self.wait_with_command_check(1)
        except Exception as e:
            print(f"{Fore.RED}❌ Не вдалося повернутися назад: {e}{Style.RESET_ALL}")
    
    async def _handle_reload_command(self):
        try:
            await self.page.reload(timeout=120000, wait_until='domcontentloaded')
            print(f"{Fore.GREEN}✅ Сторінка перезавантажена{Style.RESET_ALL}")
            await self.wait_with_command_check(2)
        except Exception as e:
            print(f"{Fore.RED}❌ Не вдалося перезавантажити сторінку: {e}{Style.RESET_ALL}")
    
    async def _handle_screenshot_command(self):
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{timestamp}.png"
            await self.page.screenshot(path=filename, full_page=True)
            print(f"{Fore.GREEN}📸 Скріншот збережено: {filename}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Не вдалося зробити скріншот: {e}{Style.RESET_ALL}")
    
    async def _handle_debug_command(self):
        try:
            current_url = self.page.url
            print(f"{Fore.CYAN}🔍 DEBUG Інформація:{Style.RESET_ALL}")
            print(f"📄 URL: {current_url}")
            
            for element_type, selectors in self.SELECTORS.items():
                found = False
                for selector in selectors:
                    element = await self.page.query_selector(selector)
                    if element:
                        print(f"✅ {element_type}: {selector}")
                        found = True
                        break
                if not found:
                    print(f"❌ {element_type}: не знайдено")
            
            buttons = await self.page.query_selector_all('button')
            links = await self.page.query_selector_all('a')
            inputs = await self.page.query_selector_all('input')
            print(f"\n📊 Елементи: {len(buttons)} кнопок, {len(links)} посилань, {len(inputs)} полів вводу")
                    
        except Exception as e:
            print(f"{Fore.RED}❌ Помилка debug: {e}{Style.RESET_ALL}")
    
    async def _handle_status_command(self):
        print(f"{Fore.CYAN}📊 СТАТУС ПАРСЕРА:{Style.RESET_ALL}")
        print(f"🔗 Сторінка: {'завантажена' if self.page else 'не завантажена'}")
        if self.page:
            print(f"📄 URL: {self.page.url}")
        print(f"⏸️ Пауза: {'так' if self.paused else 'ні'}")
        print(f"🚪 Вихід: {'так' if self.should_exit else 'ні'}")
        print(f"📈 Знайдено каналів: {len(self.channels_data)}")
        print(f"💾 Сесія: {self.session_dir}")
        if hasattr(self, 'automator') and self.automator.is_running:
            print(f"🤖 Автоматизація: активна, команда {self.automator.current_command_index + 1}/{len(self.automator.auto_commands)}")

    async def wait_for_telegram_loaded(self, timeout=120):
        """Чекаємо на завантаження Telegram Web з різними стратегіями"""
        print(f"{Fore.YELLOW}⏳ Чекаємо завантаження Telegram Web...{Style.RESET_ALL}")
        
        start_time = datetime.now()
        selectors_to_check = [
            '.chatlist',
            '.Page',
            'body',
            '#root',
            '#telegram-web-container'
        ]
        
        while (datetime.now() - start_time).total_seconds() < timeout:
            if self.should_exit:
                return False
                
            if await self.check_console_commands():
                continue
                
            for selector in selectors_to_check:
                try:
                    element = await self.page.query_selector(selector)
                    if element:
                        print(f"{Fore.GREEN}✅ Знайдено елемент: {selector}{Style.RESET_ALL}")
                        return True
                except:
                    pass
                    
            try:
                title = await self.page.title()
                if title and 'Telegram' in title:
                    print(f"{Fore.GREEN}✅ Сторінка Telegram завантажена: {title}{Style.RESET_ALL}")
                    return True
            except:
                pass
                
            await asyncio.sleep(2)
            
        print(f"{Fore.RED}❌ Не вдалося завантажити Telegram Web за {timeout} секунд{Style.RESET_ALL}")
        return False

    async def run_parser(self):
        """Запуск парсингу з real-time командами та автоматизацією"""
        async with async_playwright() as p:
            try:
                # Використовуємо launch_persistent_context для збереження сесії
                self.context = await p.chromium.launch_persistent_context(
                    user_data_dir=str(self.session_dir),
                    headless=self.headless,
                    viewport={'width': 1280, 'height': 720},
                    ignore_https_errors=True,
                    timeout=120000
                )
                
                if self.context.pages:
                    self.page = self.context.pages[0]
                else:
                    self.page = await self.context.new_page()
                
                self.page.set_default_timeout(60000)
                
                # Запуск real-time консолі
                if self.interactive:
                    self.console.start(self)
                    print(f"{Fore.GREEN}🚀 Real-time консоль активована!{Style.RESET_ALL}")
                
                # Підключення до Telethon
                try:
                    await self.client.start(phone=lambda: PHONE)
                    if await self.client.is_user_authorized():
                        logger.info("✅ Використано існуючу сесію Telethon")
                    me = await self.client.get_me()
                    print(f"👤 Userbot: {me.first_name} (@{me.username or 'no_username'})")
                except Exception as e:
                    print(f"{Fore.YELLOW}⚠️ Помилка Telethon: {e}{Style.RESET_ALL}")
                
                # Завантаження Telegram Web з повторними спробами
                max_attempts = 3
                for attempt in range(max_attempts):
                    try:
                        print(f"{Fore.YELLOW}🌐 Завантаження Telegram Web (спроба {attempt + 1}/{max_attempts})...{Style.RESET_ALL}")
                        
                        await self.page.goto(
                            'https://web.telegram.org/k/', 
                            timeout=120000,
                            wait_until='domcontentloaded'
                        )
                        
                        if await self.wait_for_telegram_loaded():
                            print(f"{Fore.GREEN}✅ Telegram Web успішно завантажено!{Style.RESET_ALL}")
                            break
                        else:
                            print(f"{Fore.YELLOW}⚠️ Спроба {attempt + 1} не вдалася{Style.RESET_ALL}")
                            
                    except Exception as e:
                        print(f"{Fore.RED}❌ Помилка завантаження (спроба {attempt + 1}): {e}{Style.RESET_ALL}")
                        
                        if attempt < max_attempts - 1:
                            print(f"{Fore.YELLOW}🔄 Повторна спроба через 5 секунд...{Style.RESET_ALL}")
                            await asyncio.sleep(5)
                else:
                    print(f"{Fore.RED}❌ Не вдалося завантажити Telegram Web після {max_attempts} спроб{Style.RESET_ALL}")
                    return
                
                # Автоматичний запуск послідовності команд
                if self.auto_mode and hasattr(self, 'automator'):
                    print(f"{Fore.CYAN}🤖 Запускаємо автоматичну послідовність команд...{Style.RESET_ALL}")
                    await self.automator.run_automated_sequence()
                
                # Основний цикл з real-time командами
                print(f"{Fore.GREEN}🎯 Готово до роботи! Вводьте команди:{Style.RESET_ALL}")
                print(f"{Fore.YELLOW}💡 Команди автоматизації: auto_start, auto_stop{Style.RESET_ALL}")
                
                while not self.should_exit:
                    try:
                        await asyncio.wait_for(self.console.new_command_event.wait(), timeout=0.1)
                    except asyncio.TimeoutError:
                        pass
                    
                    while await self.check_console_commands():
                        pass
                    
                    if not self.paused and not self.should_exit:
                        await asyncio.sleep(0.1)
                    elif self.paused:
                        await asyncio.sleep(0.1)
                        
            except Exception as e:
                logger.error(f"Критична помилка: {e}")
                print(f"{Fore.RED}❌ Критична помилка: {e}{Style.RESET_ALL}")
            finally:
                if self.interactive and hasattr(self, 'console'):
                    self.console.stop()
                if hasattr(self, 'client') and self.client.is_connected():
                    await self.client.disconnect()

    async def save_results(self):
        """Збереження результатів"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.results_dir / f"web_parser_results_{timestamp}.json"
        
        data = {
            'parsed_at': datetime.now().isoformat(),
            'total_commands_executed': getattr(self.automator, 'current_command_index', 0) if hasattr(self, 'automator') else 0,
            'channels_data': self.channels_data,
            'invite_data': getattr(self, 'invite_data', []),
            'member_data': getattr(self, 'member_data', [])
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"{Fore.GREEN}💾 Збережено: {filename}{Style.RESET_ALL}")
        
        # Виводимо зібрані дані
        if hasattr(self, 'invite_data') and self.invite_data:
            print(f"{Fore.CYAN}📊 Знайдено даних про запрошення: {len(self.invite_data)}{Style.RESET_ALL}")
        if hasattr(self, 'member_data') and self.member_data:
            print(f"{Fore.CYAN}👥 Знайдено даних про учасників: {len(self.member_data)}{Style.RESET_ALL}")

    async def run(self):
        """Запуск парсера"""
        print(f"{Fore.CYAN}💾 Використовується сесія з: {self.session_dir}{Style.RESET_ALL}")
        await self.run_parser()
        if not self.should_exit:
            await self.save_results()

async def main():
    import argparse
    
    arg_parser = argparse.ArgumentParser(description='Парсер Telegram admin каналів з автоматизацією')
    arg_parser.add_argument('--headless', action='store_true', help='Фоновий режим')
    arg_parser.add_argument('--no-interactive', action='store_true', help='Вимкнути інтерактивний режим')
    arg_parser.add_argument('--no-auto', action='store_true', help='Вимкнути автоматичний режим')
    
    args = arg_parser.parse_args()
    
    print(f"{Fore.CYAN}🚀 Запуск автоматизованого парсера...{Style.RESET_ALL}")
    
    parser = TelegramAdminParser(
        headless=args.headless,
        interactive=not args.no_interactive,
        auto_mode=not args.no_auto
    )
    
    try:
        await parser.run()
        print(f"{Fore.GREEN}✅ Завершено!{Style.RESET_ALL}")
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}⚠️ Програму перервано користувачем{Style.RESET_ALL}")
    except Exception as e:
        print(f"{Fore.RED}❌ Непередбачена помилка: {e}{Style.RESET_ALL}")

if __name__ == "__main__":
    asyncio.run(main())