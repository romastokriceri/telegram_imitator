import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict, field
from datetime import datetime
from pathlib import Path

from playwright.async_api import async_playwright, Page, ElementHandle, BrowserContext
from bs4 import BeautifulSoup
import colorama
from colorama import Fore, Style

# Імпорт DOM Analyzer
from dom_analyzer import DOMAnalyzer, DOMAnalysisResult, analyze_dom_file

# Ініціалізація colorama для кольорового виводу
colorama.init()

# Налаштування логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('telegram_parser.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class InviteLink:
    """Клас для зберігання даних про запрошувальне посилання"""
    url: str
    subscribers_count: int
    subscribers: List[str]
    channel_name: str
    timestamp: str

@dataclass
class DebugInfo:
    """Клас для зберігання debug інформації"""
    step: str
    success: bool
    selector: str
    error: Optional[str] = None
    screenshot_path: Optional[str] = None
    dom_snapshot: Optional[str] = None
    found_elements: int = 0
    timestamp: str = ""

@dataclass
class ParserConfig:
    """Конфігурація парсера"""
    headless: bool = False
    timeout: int = 30000
    max_channels: int = 5
    auto_update_selectors: bool = True
    selector_update_interval: int = 2  # Оновлювати селектори кожні N каналів

class TelegramWebParser:
    """Парсер для Telegram Web з інтегрованим DOM аналізом"""
    
    # Базові селектори
    BASE_SELECTORS = {
        'channel_item': '#folders-container > div > div.chatlist-top.has-contacts > ul > a.row.no-wrap.row-with-padding.row-clickable.hover-effect.rp.chatlist-chat.chatlist-chat-bigger.row-big',
        'channel_name': '#column-center > div.chats-container.tabs-container > div > div.sidebar-header.topbar.has-avatar.is-pinned-message-shown > div.chat-info-container > div.chat-info > div',
        'edit_button': '#column-right > div > div > div.sidebar-header > div > div.transition-item.active > button > span',
        'invite_links_button': '#column-right > div > div.tabs-tab.sidebar-slider-item.scrollable-y-bordered.edit-peer-container.edit-group-container.active > div.sidebar-content > div > div:nth-child(3) > div.sidebar-left-section > div > div:nth-child(1) > div.c-ripple',
        'invite_link_text': '#column-right > div > div.tabs-tab.sidebar-slider-item.scrolled-start.scrolled-end.scrollable-y-bordered.active > div.selector.selector-round.selector-right > div > div > div:nth-child(3) > div > div > div.invite-link-container > div > div.invite-link-text',
        'subscribers_count': '#column-right > div > div.tabs-tab.sidebar-slider-item.scrolled-start.scrolled-end.scrollable-y-bordered.active > div.selector.selector-round.selector-right > div > div > div.sidebar-left-section-container.selector-list-section-container > div > div:nth-child(2) > div > span',
        'subscriber_item': '#column-right > div > div.tabs-tab.sidebar-slider-item.scrolled-start.scrolled-end.scrollable-y-bordered.active > div.selector.selector-round.selector-right > div > div > div.sidebar-left-section-container.selector-list-section-container > div > div.sidebar-left-section-content.selector-list-section-content > ul > a'
    }
    
    # Альтернативні селектори
    FALLBACK_SELECTORS = {
        'channel_item': [
            'a.chatlist-chat',
            '.chatlist-chat',
            'a[href*="/im"]',
            '.row.chatlist-chat',
            '.chat-list a'
        ],
        'channel_name': [
            '.chat-info div',
            '.peer-title',
            '.topbar .chat-info',
            'div.chat-info > div',
            '.dialog-title'
        ],
        'edit_button': [
            'button:has-text("Edit")',
            'button:has-text("EDIT")',
            'button span:has-text("Edit")',
            '.transition-item button',
            'button.i-edit'
        ],
        'invite_links_button': [
            'div:has-text("Invite links")',
            'div:has-text("Invite Links")',
            '.c-ripple:has-text("Invite")',
            'div.sidebar-left-section div:has-text("Invite")',
            'button:has-text("Invite")'
        ],
        'invite_link_text': [
            '.invite-link-text',
            'div.invite-link-text',
            '.invite-link-container div',
            'div:has-text("t.me/")',
            'input[value*="t.me/"]'
        ],
        'subscribers_count': [
            'span:has-text("subscribers")',
            'span:has-text("members")',
            '.selector-list-section-container span',
            'div:has-text("subscribers") span',
            '.badge:has-text("members")'
        ],
        'subscriber_item': [
            '.selector-list-section-content a',
            'ul a[href*="/im"]',
            '.sidebar-left-section-content a',
            'a.row',
            '.user-list a'
        ]
    }
    
    def __init__(self, config: Optional[ParserConfig] = None):
        self.config = config or ParserConfig()
        self.debug_info: List[DebugInfo] = []
        self.current_selectors: Dict[str, str] = self.BASE_SELECTORS.copy()
        self.dom_analyzer: Optional[DOMAnalyzer] = None
        self.dom_analysis_results: Optional[DOMAnalysisResult] = None
        
        # Створення директорій для debug
        self.screenshots_dir = Path("debug_screenshots")
        self.screenshots_dir.mkdir(exist_ok=True)
        self.dom_snapshots_dir = Path("dom_snapshots")
        self.dom_snapshots_dir.mkdir(exist_ok=True)
        self.results_dir = Path("parsing_results")
        self.results_dir.mkdir(exist_ok=True)
        
        # Playwright objects
        self.playwright = None
        self.browser = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
    
    async def init_browser(self):
        """Ініціалізація браузера"""
        logger.info("🚀 Запуск браузера...")
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.config.headless,
            args=[
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-web-security',
                '--allow-running-insecure-content',
                '--disable-features=VizDisplayCompositor'
            ]
        )
        
        self.context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            java_script_enabled=True,
            bypass_csp=True
        )
        
        self.page = await self.context.new_page()
        
        # Налаштування обробників подій
        self.page.on("console", lambda msg: logger.debug(f"CONSOLE: {msg.text}"))
        self.page.on("pageerror", lambda err: logger.error(f"PAGE ERROR: {err}"))
        self.page.on("response", lambda response: 
                    logger.debug(f"RESPONSE: {response.status} {response.url}") if response.status != 200 else None)
        
        # Налаштування таймаутів
        self.page.set_default_timeout(self.config.timeout)
        
    async def save_debug_info(self, step: str, success: bool, selector: str, 
                            error: Optional[str] = None, found_elements: int = 0):
        """Збереження debug інформації"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Скріншот
        screenshot_path = self.screenshots_dir / f"{step}_{timestamp}.png"
        try:
            await self.page.screenshot(path=str(screenshot_path), full_page=True)
        except Exception as e:
            logger.error(f"Не вдалося зробити скріншот: {e}")
            screenshot_path = None
            
        # DOM snapshot
        dom_snapshot_path = self.dom_snapshots_dir / f"{step}_{timestamp}.html"
        try:
            content = await self.page.content()
            dom_snapshot_path.write_text(content, encoding='utf-8')
        except Exception as e:
            logger.error(f"Не вдалося зберегти DOM: {e}")
            dom_snapshot_path = None
            
        debug_entry = DebugInfo(
            step=step,
            success=success,
            selector=selector,
            error=error,
            screenshot_path=str(screenshot_path) if screenshot_path else None,
            dom_snapshot=str(dom_snapshot_path) if dom_snapshot_path else None,
            found_elements=found_elements,
            timestamp=timestamp
        )
        
        self.debug_info.append(debug_entry)
        
        # Кольоровий вивід
        status_color = Fore.GREEN if success else Fore.RED
        status_icon = "✓" if success else "✗"
        print(f"{status_color}{status_icon} {step}: {found_elements} елементів{Style.RESET_ALL}")
        if error:
            print(f"{Fore.YELLOW}  Помилка: {error}{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}  Селектор: {selector}{Style.RESET_ALL}")
    
    async def analyze_current_dom(self, step_name: str = "dom_analysis") -> bool:
        """Аналіз поточного DOM та оновлення селекторів"""
        try:
            dom_content = await self.page.content()
            self.dom_analyzer = DOMAnalyzer(dom_content)
            self.dom_analysis_results = self.dom_analyzer.analyze_telegram_dom()
            
            # Оновлення селекторів на основі рекомендацій
            updated_count = 0
            for recommendation in self.dom_analysis_results.recommendations:
                if recommendation['element_type'] in ['channel', 'channel_list']:
                    self.current_selectors['channel_item'] = recommendation['selector']
                    updated_count += 1
                elif recommendation['element_type'] == 'message':
                    self.current_selectors['message_container'] = recommendation['selector']
                    updated_count += 1
            
            logger.info(f"🔄 Оновлено {updated_count} селекторів на основі DOM аналізу")
            
            # Збереження аналізу
            analysis_file = self.dom_snapshots_dir / f"dom_analysis_{step_name}_{datetime.now().strftime('%H%M%S')}.json"
            with open(analysis_file, 'w', encoding='utf-8') as f:
                json.dump(asdict(self.dom_analysis_results), f, indent=2, ensure_ascii=False)
            
            await self.save_debug_info(step_name, True, "DOM analysis", found_elements=updated_count)
            return True
            
        except Exception as e:
            logger.error(f"Помилка при аналізі DOM: {e}")
            await self.save_debug_info(step_name, False, "DOM analysis", error=str(e))
            return False
    
    async def smart_try_selectors(self, element_type: str, step: str, 
                                action: str = 'find') -> Optional[Any]:
        """Розумна спроба селекторів з автоматичним оновленням"""
        # Список селекторів для спроби
        selectors_to_try = []
        
        # Додаємо поточний селектор
        if element_type in self.current_selectors:
            selectors_to_try.append(self.current_selectors[element_type])
        
        # Додаємо fallback селектори
        if element_type in self.FALLBACK_SELECTORS:
            selectors_to_try.extend(self.FALLBACK_SELECTORS[element_type])
        
        # Видаляємо дублікати
        selectors_to_try = list(dict.fromkeys(selectors_to_try))
        
        # Перша спроба
        result = await self._try_selectors_list(selectors_to_try, step, action)
        
        # Якщо не вдалося і автоматичне оновлення увімкнене
        if result is None and self.config.auto_update_selectors:
            logger.warning(f"Селектори для {element_type} не спрацювали, аналізую DOM...")
            if await self.analyze_current_dom(f"update_{element_type}_selectors"):
                # Пробуємо знову з оновленими селекторами
                if element_type in self.current_selectors:
                    result = await self._try_selectors_list(
                        [self.current_selectors[element_type]], 
                        f"retry_{step}", 
                        action
                    )
        
        return result
    
    async def _try_selectors_list(self, selectors: List[str], step: str, 
                                action: str) -> Optional[Any]:
        """Спроба списку селекторів"""
        for selector in selectors:
            try:
                if not selector or selector.strip() == '':
                    continue
                    
                logger.debug(f"Спроба селектора: {selector}")
                
                if action == 'find':
                    element = await self.page.query_selector(selector)
                    if element:
                        await self.save_debug_info(step, True, selector, found_elements=1)
                        return element
                        
                elif action == 'find_all':
                    elements = await self.page.query_selector_all(selector)
                    if elements:
                        await self.save_debug_info(step, True, selector, found_elements=len(elements))
                        return elements
                        
                elif action == 'click':
                    await self.page.wait_for_selector(selector, timeout=5000, state='visible')
                    await self.page.click(selector)
                    await self.save_debug_info(step, True, selector, found_elements=1)
                    return True
                    
                elif action == 'wait':
                    await self.page.wait_for_selector(selector, timeout=5000)
                    await self.save_debug_info(step, True, selector, found_elements=1)
                    return True
                    
            except Exception as e:
                logger.debug(f"Селектор {selector} не спрацював: {e}")
                continue
                
        await self.save_debug_info(step, False, str(selectors), 
                                 error="Жоден селектор не спрацював")
        return None
    
    async def parse_channel(self, channel_element: ElementHandle) -> Optional[Dict]:
        """Парсинг конкретного каналу"""
        channel_data = {
            'name': None,
            'invite_links': [],
            'error': None,
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            # Клік на канал
            await channel_element.click()
            await asyncio.sleep(2)
            
            # Отримання назви каналу
            name_element = await self.smart_try_selectors('channel_name', 'get_channel_name', 'find')
            if name_element:
                channel_data['name'] = await name_element.text_content()
                logger.info(f"📢 Обробка каналу: {channel_data['name']}")
            
            # Спроба відкриття налаштувань
            if name_element:
                await name_element.click()
                await asyncio.sleep(2)
            
            # Клік на Edit
            edit_clicked = await self.smart_try_selectors('edit_button', 'click_edit', 'click')
            if not edit_clicked:
                logger.warning("Не вдалося знайти кнопку Edit")
                channel_data['error'] = "Edit button not found"
                return channel_data
                
            await asyncio.sleep(2)
            
            # Клік на Invite Links
            invite_clicked = await self.smart_try_selectors('invite_links_button', 'click_invite_links', 'click')
            if not invite_clicked:
                logger.warning("Не вдалося знайти Invite Links")
                channel_data['error'] = "Invite Links button not found"
                return channel_data
                
            await asyncio.sleep(2)
            
            # Отримання списку посилань
            link_elements = await self.smart_try_selectors('invite_link_text', 'get_invite_links', 'find_all')
            
            if link_elements:
                for i, link_element in enumerate(link_elements[:3]):  # Обмежуємо кількість посилань
                    try:
                        link_text = await link_element.text_content()
                        if link_text and 't.me/' in link_text:
                            
                            # Клік на посилання для отримання деталей
                            await link_element.click()
                            await asyncio.sleep(2)
                            
                            # Отримання кількості підписників
                            count_element = await self.smart_try_selectors('subscribers_count', 'get_subscribers_count', 'find')
                            
                            subscribers_count = 0
                            if count_element:
                                count_text = await count_element.text_content()
                                # Витягування числа з тексту
                                import re
                                numbers = re.findall(r'\d+', count_text)
                                if numbers:
                                    subscribers_count = int(numbers[0])
                            
                            # Отримання списку підписників
                            subscriber_elements = await self.smart_try_selectors('subscriber_item', 'get_subscribers', 'find_all')
                            
                            subscribers = []
                            if subscriber_elements:
                                for sub_element in subscriber_elements[:20]:  # Обмежуємо кількість
                                    sub_text = await sub_element.text_content()
                                    if sub_text:
                                        subscribers.append(sub_text.strip())
                            
                            invite_link_data = InviteLink(
                                url=link_text.strip(),
                                subscribers_count=subscribers_count,
                                subscribers=subscribers,
                                channel_name=channel_data['name'],
                                timestamp=datetime.now().isoformat()
                            )
                            
                            channel_data['invite_links'].append(asdict(invite_link_data))
                            
                            # Повернення назад
                            await self.page.go_back()
                            await asyncio.sleep(1)
                            
                    except Exception as e:
                        logger.error(f"Помилка при обробці посилання {i}: {e}")
                        continue
            else:
                logger.warning("Не знайдено invite посилань")
                        
        except Exception as e:
            logger.error(f"Помилка при парсингу каналу: {e}")
            channel_data['error'] = str(e)
            
        return channel_data
    
    async def find_channels_alternative(self) -> Optional[List[ElementHandle]]:
        """Альтернативні методи пошуку каналів"""
        methods = [
            self._find_channels_by_href,
            self._find_channels_by_class_pattern,
            self._find_channels_by_structure
        ]
        
        for method in methods:
            try:
                channels = await method()
                if channels:
                    logger.info(f"Знайдено {len(channels)} каналів через альтернативний метод")
                    return channels
            except Exception as e:
                logger.debug(f"Альтернативний метод не спрацював: {e}")
        
        return None
    
    async def _find_channels_by_href(self) -> List[ElementHandle]:
        """Пошук каналів за посиланнями"""
        all_links = await self.page.query_selector_all('a[href*="/im"]')
        channels = []
        
        for link in all_links:
            try:
                text = await link.text_content()
                href = await link.get_attribute('href')
                if text and href and len(text.strip()) > 2:
                    channels.append(link)
            except:
                continue
        
        return channels
    
    async def _find_channels_by_class_pattern(self) -> List[ElementHandle]:
        """Пошук каналів за патернами класів"""
        class_patterns = ['chat', 'peer', 'dialog', 'channel']
        channels = []
        
        for pattern in class_patterns:
            elements = await self.page.query_selector_all(f'[class*="{pattern}"]')
            channels.extend(elements)
        
        return list(set(channels))  # Видаляємо дублікати
    
    async def _find_channels_by_structure(self) -> List[ElementHandle]:
        """Пошук каналів за структурною аналізою"""
        # Шукаємо контейнери, які можуть містити список каналів
        containers = await self.page.query_selector_all('ul, div[class*="list"], div[class*="container"]')
        channels = []
        
        for container in containers:
            try:
                # Шукаємо елементи всередині контейнера
                items = await container.query_selector_all('a, div[class*="item"], div[class*="chat"]')
                if len(items) > 2:  # Ймовірно список
                    channels.extend(items)
            except:
                continue
        
        return channels
    
    async def save_results(self, results: List[Dict], filename: str = None) -> str:
        """Збереження результатів парсингу"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = self.results_dir / f"telegram_parsed_data_{timestamp}.json"
        else:
            filename = self.results_dir / filename
        
        result_data = {
            'parsed_at': datetime.now().isoformat(),
            'config': asdict(self.config),
            'channels': results,
            'debug_info': [asdict(d) for d in self.debug_info],
            'used_selectors': self.current_selectors
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(result_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"💾 Результати збережено в: {filename}")
        return str(filename)
    
    async def save_current_selectors(self) -> str:
        """Збереження поточних селекторів"""
        selector_file = self.results_dir / "current_selectors.json"
        selector_data = {
            'selectors': self.current_selectors,
            'updated_at': datetime.now().isoformat(),
            'config': asdict(self.config)
        }
        
        with open(selector_file, 'w', encoding='utf-8') as f:
            json.dump(selector_data, f, indent=2, ensure_ascii=False)
        
        return str(selector_file)
    
    async def load_selectors(self, file_path: str) -> bool:
        """Завантаження селекторів з файлу"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if 'selectors' in data:
                self.current_selectors.update(data['selectors'])
                logger.info(f"Завантажено {len(data['selectors'])} селекторів")
                return True
        except Exception as e:
            logger.error(f"Помилка при завантаженні селекторів: {e}")
        
        return False
    
    async def parse_telegram_web(self, url: str = "https://web.telegram.org/k/") -> List[Dict]:
        """Основний метод парсингу Telegram Web"""
        results = []
        
        try:
            await self.init_browser()
            
            logger.info(f"📱 Відкриття Telegram Web: {url}")
            await self.page.goto(url, wait_until='networkidle')
            
            # Очікування на вхід
            print(f"\n{Fore.YELLOW}⏳ Будь ласка, увійдіть в Telegram Web...{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}💡 Після входу натисніть Enter в консолі{Style.RESET_ALL}")
            input()
            
            # Первинний аналіз DOM
            await self.analyze_current_dom("after_login")
            await asyncio.sleep(2)
            
            # Пошук каналів
            channel_elements = await self.smart_try_selectors('channel_item', 'get_channels', 'find_all')
            
            # Альтернативний пошук, якщо не знайдено
            if not channel_elements:
                logger.warning("Стандартні селектори не знайшли канали, пробую альтернативні методи...")
                channel_elements = await self.find_channels_alternative()
            
            if not channel_elements:
                logger.error("Не знайдено жодного каналу")
                return results
                
            logger.info(f"✅ Знайдено {len(channel_elements)} каналів")
            
            # Обробка каналів
            for i, channel in enumerate(channel_elements[:self.config.max_channels]):
                logger.info(f"🔍 Обробка каналу {i+1}/{min(self.config.max_channels, len(channel_elements))}")
                
                # Періодичне оновлення селекторів
                if self.config.auto_update_selectors and i % self.config.selector_update_interval == 0:
                    await self.analyze_current_dom(f"during_parsing_{i}")
                
                channel_data = await self.parse_channel(channel)
                if channel_data:
                    results.append(channel_data)
                    logger.info(f"✅ Оброблено: {channel_data.get('name', 'Unknown')} "
                              f"({len(channel_data.get('invite_links', []))} посилань)")
                
                # Повернення до головної сторінки
                await self.page.goto(url)
                await asyncio.sleep(2)
            
            # Фінальний аналіз
            await self.analyze_current_dom("final_analysis")
            
            return results
            
        except Exception as e:
            logger.error(f"Критична помилка: {e}")
            await self.save_debug_info('critical_error', False, 'N/A', error=str(e))
            return results
            
        finally:
            await self.cleanup()
    
    async def cleanup(self):
        """Очищення ресурсів"""
        try:
            if hasattr(self, 'browser') and self.browser:
                await self.browser.close()
            if hasattr(self, 'playwright') and self.playwright:
                await self.playwright.stop()
        except Exception as e:
            logger.error(f"Помилка при очищенні: {e}")
    
    def generate_debug_report(self) -> str:
        """Генерація HTML звіту про помилки"""
        report_path = self.results_dir / f"debug_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Telegram Parser Debug Report</title>
            <meta charset="utf-8">
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }}
                .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
                .success {{ background-color: #d4edda; border-left: 4px solid #28a745; padding: 15px; margin: 10px 0; }}
                .error {{ background-color: #f8d7da; border-left: 4px solid #dc3545; padding: 15px; margin: 10px 0; }}
                .warning {{ background-color: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin: 10px 0; }}
                img {{ max-width: 300px; height: auto; border: 1px solid #ddd; margin: 5px; }}
                pre {{ background-color: #f8f9fa; padding: 15px; border-radius: 5px; overflow-x: auto; font-size: 12px; }}
                .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; margin: 20px 0; }}
                .stat-item {{ background: #e9ecef; padding: 10px; border-radius: 5px; text-align: center; }}
                h1, h2, h3 {{ color: #333; }}
                .timestamp {{ color: #6c757d; font-size: 14px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📊 Telegram Parser Debug Report</h1>
                <p class="timestamp">Generated at: {datetime.now().isoformat()}</p>
                
                <div class="stats">
                    <div class="stat-item">
                        <h3>Total Steps</h3>
                        <p>{len(self.debug_info)}</p>
                    </div>
                    <div class="stat-item">
                        <h3>Success</h3>
                        <p>{len([d for d in self.debug_info if d.success])}</p>
                    </div>
                    <div class="stat-item">
                        <h3>Errors</h3>
                        <p>{len([d for d in self.debug_info if not d.success])}</p>
                    </div>
                </div>
        """
        
        for info in self.debug_info:
            css_class = 'success' if info.success else 'error'
            status = '✓ Success' if info.success else '✗ Failed'
            
            html_content += f"""
                <div class="{css_class}">
                    <h3>{info.step} - {status}</h3>
                    <p class="timestamp">{info.timestamp}</p>
                    <p><strong>Selector:</strong> <code>{info.selector}</code></p>
                    <p><strong>Elements found:</strong> {info.found_elements}</p>
                    {f'<p><strong>Error:</strong> {info.error}</p>' if info.error else ''}
                    {f'<p><strong>Screenshot:</strong> <a href="{info.screenshot_path}" target="_blank">View</a></p>' if info.screenshot_path else ''}
                    {f'<p><strong>DOM Snapshot:</strong> <a href="{info.dom_snapshot}" target="_blank">View</a></p>' if info.dom_snapshot else ''}
                </div>
            """
            
        html_content += """
            </div>
        </body>
        </html>
        """
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"📄 Звіт збережено: {report_path}")
        return str(report_path)

async def main():
    """Головна функція"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Telegram Web Parser with DOM Analysis')
    parser.add_argument('--dom-file', help='Path to DOM file for analysis')
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    parser.add_argument('--timeout', type=int, default=30000, help='Timeout in milliseconds')
    parser.add_argument('--max-channels', type=int, default=5, help='Maximum channels to parse')
    parser.add_argument('--load-selectors', help='Load selectors from JSON file')
    parser.add_argument('--debug-report', action='store_true', help='Generate debug report after parsing')
    parser.add_argument('--no-auto-update', action='store_true', help='Disable auto selector updates')
    parser.add_argument('--url', default="https://web.telegram.org/k/", help='Telegram Web URL')
    
    args = parser.parse_args()
    
    # Конфігурація
    config = ParserConfig(
        headless=args.headless,
        timeout=args.timeout,
        max_channels=args.max_channels,
        auto_update_selectors=not args.no_auto_update
    )
    
    telegram_parser = TelegramWebParser(config)
    
    # Завантаження селекторів
    if args.load_selectors:
        await telegram_parser.load_selectors(args.load_selectors)
    
    if args.dom_file:
        # Аналіз DOM файлу
        results = analyze_dom_file(args.dom_file)
        if results:
            print(f"{Fore.GREEN}✅ DOM аналіз завершено успішно!{Style.RESET_ALL}")
    else:
        # Парсинг Telegram Web
        results = await telegram_parser.parse_telegram_web(args.url)
        
        # Збереження результатів
        if results:
            output_file = await telegram_parser.save_results(results)
            print(f"{Fore.GREEN}✅ Парсинг завершено! Знайдено {len(results)} каналів{Style.RESET_ALL}")
            print(f"{Fore.CYAN}💾 Результати: {output_file}{Style.RESET_ALL}")
            
            # Збереження селекторів
            selector_file = await telegram_parser.save_current_selectors()
            print(f"{Fore.CYAN}💾 Селектори: {selector_file}{Style.RESET_ALL}")
        
    # Звіт про помилки
    if args.debug_report:
        report_file = telegram_parser.generate_debug_report()
        print(f"{Fore.CYAN}📊 Звіт: {report_file}{Style.RESET_ALL}")

if __name__ == "__main__":
    asyncio.run(main())