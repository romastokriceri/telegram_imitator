#!/usr/bin/env python3
# improved_web_parser.py - Стабільний Telegram Web парсер

import os
import sys
import asyncio
import sqlite3
import platform
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Union
from pathlib import Path
from random import choice

# Windows event loop фікс
if platform.system() == 'Windows':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

# Додаємо поточну директорію до шляху
sys.path.append(str(Path(__file__).parent))

# Перевірка та імпорт залежностей
try:
    from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
    PLAYWRIGHT_OK = True
except ImportError as e:
    PLAYWRIGHT_OK = False
    PLAYWRIGHT_ERROR = str(e)

# Імпорт конфігурації
try:
    from config import DATABASE_PATH, CHANNEL_ID, API_ID, API_HASH, PHONE, CHANNELS_LIST
except ImportError:
    DATABASE_PATH = 'analytics.db'
    CHANNEL_ID = None
    API_ID = API_HASH = PHONE = None
    CHANNELS_LIST = []

class TelegramWebParser:
    """Покращений парсер Telegram Web з стабільними селекторами"""
    
    def __init__(self, headless: bool = True, debug: bool = True):
        self.headless = headless
        self.debug = debug
        
        # Playwright компоненти
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        
        # Стан парсингу
        self.is_authorized = False
        self.current_channel = None
        self.results = {}
        
        # Селектори (оновлені для Telegram Web 2025)
        self.selectors = {
            'auth': [
                '.chatlist',
                '.chat-list',
                '.left-column .chatlist',
                '.dialogs-container',
                '[class*="chat-list"]'
            ],
            'search_btn': [
                'button.c-ripple',  # Оновлено для Telegram Web 2025
                '.Button.tiny.primary',
                '.sidebar-header .btn-icon',
                '.search-button',
                'button[title*="Search"]',
                '.tgico-search',
                '[data-testid="search-button"]'
            ],
            'search_input': [
                'input.search-group',  # Оновлено для Telegram Web 2025
                'input.input-field',
                'input.input-search',
                '.search-input input',
                'input[placeholder*="Search"]',
                'input[placeholder*="Поиск"]',
                'input[type="text"]'
            ],
            'chat_result': [
                '.chatlist-chat',
                '.search-result-chat',
                '.dialog-item',
                '.chat-item',
                '[data-peer-id]'
            ],
            'channel_header': [
                '.peer-title',
                '.chat-title',
                '.channel-title',
                '.top-bar .title',
                '.chat-info-container .title'
            ],
            'invite_links_btn': [
                'text=/Invite Links/i',
                'text=/Запрошувальні посилання/i',
                'text=/Ссылки приглашения/i',
                '.management-item:has-text("Invite")',
                '.row:has-text("Invite")',
                'button:has-text("Invite")'
            ],
            'link_rows': [
                '.row',
                '.list-item',
                '.invite-link-row',
                '[class*="invite"]',
                '.management-row'
            ],
            'link_input': [
                'input[readonly]',
                'input[value*="t.me"]',
                '.link-input input',
                'input.form-control',
                'textarea[readonly]'
            ],
            'back_btn': [
                '.tgico-arrow-left',
                '.back-button',
                'button[title*="Back"]',
                '.btn-back',
                '[data-testid="back-button"]'
            ],
            'messages_container': [
                '.messages-container',
                '.chat-container'
            ]
        }
    
    async def __aenter__(self):
        """Async context manager entry"""
        await self.setup()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.cleanup()
    
    def log(self, message: str, level: str = "INFO"):
        """Логування з рівнями"""
        if not self.debug:
            return
            
        timestamp = datetime.now().strftime("%H:%M:%S")
        icons = {
            "INFO": "ℹ️",
            "SUCCESS": "✅", 
            "ERROR": "❌",
            "WARNING": "⚠️",
            "DEBUG": "🔍"
        }
        icon = icons.get(level, "📝")
        print(f"[{timestamp}] {icon} {message}")
    
    async def setup(self):
        """Налаштування браузера з persistent context"""
        if not PLAYWRIGHT_OK:
            raise Exception(f"Playwright не встановлено: {PLAYWRIGHT_ERROR}\n"
                          f"Встановіть: pip install playwright && playwright install chromium")
        
        self.log("Запуск браузера...")
        
        try:
            self.playwright = await async_playwright().start()
            
            # Налаштування браузера
            browser_args = [
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-gpu',
                '--enable-javascript'
            ]
            
            # Випадковий user agent для уникнення блокування
            user_agents = [
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36',
                'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/605.1.15',
                'Mozilla/5.0 (X11; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/117.0'
            ]
            
            # Створюємо директорію для збереження сесії
            user_data_dir = Path("browser_data")
            user_data_dir.mkdir(exist_ok=True)
            
            # Використовуємо persistent context для збереження авторизації
            self.context = await self.playwright.chromium.launch_persistent_context(
                user_data_dir=str(user_data_dir),
                headless=self.headless,
                args=browser_args,
                viewport={'width': 1280, 'height': 720},
                user_agent=choice(user_agents),
                locale='uk-UA',
                java_script_enabled=True
            )
            
            # Беремо першу сторінку з контексту
            pages = self.context.pages
            if pages:
                self.page = pages[0]
            else:
                self.page = await self.context.new_page()
            
            # Блокування ресурсів для швидкості
            await self.page.route('**/*.{png,jpg,jpeg,gif,svg,ico}', 
                                lambda route: route.abort())
            await self.page.route('**/*.{css,woff,woff2}', 
                                lambda route: route.abort())
            
            self.log("Браузер готовий", "SUCCESS")
            
        except Exception as e:
            await self.cleanup()
            raise Exception(f"Помилка налаштування: {e}")
    
    async def goto_with_retry(self, url: str, retries: int = 3, delay: int = 2) -> bool:
        """Навігація з повторними спробами"""
        for attempt in range(retries):
            try:
                if not self.page or self.page.is_closed():
                    self.log("Сторінка закрита, створення нової...", "WARNING")
                    self.page = await self.context.new_page()
                await self.page.goto(url, wait_until='domcontentloaded', timeout=30000)
                return True
            except Exception as e:
                self.log(f"Спроба {attempt + 1}/{retries} не вдалася: {e}", "WARNING")
                await asyncio.sleep(delay)
        return False
    
    async def find_element_by_selectors(self, selectors: List[str], 
                                      timeout: int = 10000) -> Optional[str]:
        """Знаходить елемент за списком селекторів"""
        if not self.page or self.page.is_closed():
            self.log("Сторінка закрита, не можу шукати елементи", "WARNING")
            return None
            
        for selector in selectors:
            try:
                await self.page.wait_for_selector(selector, timeout=timeout, state='visible')
                return selector
            except PlaywrightTimeout:
                continue
            except Exception as e:
                self.log(f"Помилка селектора {selector}: {e}", "DEBUG")
                continue
        return None
    
    async def click_by_selectors(self, selectors: List[str], 
                               timeout: int = 10000) -> bool:
        """Клікає по елементу з fallback селекторами"""
        if not self.page or self.page.is_closed():
            self.log("Сторінка закрита, не можу клікати", "WARNING")
            return False
            
        for selector in selectors:
            try:
                await self.page.wait_for_selector(selector, timeout=timeout, state='visible')
                await self.page.click(selector, timeout=timeout)
                await asyncio.sleep(0.5)  # Додаткове очікування після кліку
                return True
            except PlaywrightTimeout:
                continue
            except Exception as e:
                self.log(f"Помилка кліку {selector}: {e}", "DEBUG")
                continue
        return False
    
    async def check_auth_status(self) -> bool:
        """Перевірка статусу авторизації"""
        try:
            await self.page.goto('https://web.telegram.org/k/', 
                               wait_until='domcontentloaded',
                               timeout=30000)
            await asyncio.sleep(2)
            
            auth_selector = await self.find_element_by_selectors(
                self.selectors['auth'], timeout=3000
            )
            
            if auth_selector:
                self.log("Авторизовано (перевірка cookies)", "SUCCESS")
                self.is_authorized = True
                return True
            
            return False
        except Exception:
            return False
    
    async def load_saved_cookies(self) -> bool:
        """Завантаження збережених cookies"""
        try:
            if not os.path.exists('browser_cookies.json'):
                return False
            
            with open('browser_cookies.json', 'r') as f:
                import json
                cookies = json.load(f)
            
            await self.context.add_cookies(cookies)
            self.log("Cookies завантажено", "SUCCESS")
            return True
            
        except Exception as e:
            self.log(f"Помилка завантаження cookies: {e}", "WARNING")
            return False
    
    async def _login_via_gui(self) -> bool:
        """Авторизація через GUI (QR код)"""
        self.log("Відкриваємо Telegram Web для авторизації...")
        
        try:
            await self.page.goto('https://web.telegram.org/k/', 
                               wait_until='domcontentloaded',
                               timeout=60000)
            await asyncio.sleep(3)
            
            # Очікуємо QR код
            qr_selectors = [
                '.qr-login',
                '.qr-code',
                'canvas[class*="qr"]',
                'img[src*="qr"]'
            ]
            
            qr_selector = await self.find_element_by_selectors(qr_selectors, timeout=5000)
            
            if qr_selector:
                self.log("📱 Відскануйте QR-код в мобільному додатку Telegram", "INFO")
                self.log("Чекаємо на авторизацію...", "INFO")
            
            # Очікуємо авторизацію (до 5 хвилин)
            for attempt in range(60):
                if await self.check_auth_status():
                    self.log("Авторизація успішна!", "SUCCESS")
                    
                    # Зберігаємо cookies для майбутнього використання
                    cookies = await self.context.cookies()
                    with open('browser_cookies.json', 'w') as f:
                        import json
                        json.dump(cookies, f)
                    
                    return True
                
                await asyncio.sleep(5)
                if attempt % 6 == 0:
                    self.log(f"Очікування авторизації... ({attempt//6 + 1}/5 хвилин)")
            
            self.log("Авторизація не вдалась", "ERROR")
            return False
            
        except Exception as e:
            self.log(f"Помилка GUI авторизації: {e}", "ERROR")
            return False
    
    async def login_to_telegram(self) -> bool:
        """Універсальна авторизація"""
        self.log("Спроба авторизації...")
        
        # Спочатку пробуємо завантажити cookies
        if await self.load_saved_cookies():
            if await self.check_auth_status():
                self.log("Авторизовано через збережені cookies!", "SUCCESS")
                return True
        
        # Якщо не авторизовані, пробуємо GUI авторизацію
        if not self.headless:
            return await self._login_via_gui()
        else:
            self.log("Headless режим: авторизація через UI неможлива", "ERROR")
            self.log("Спочатку авторизуйтесь з GUI: --gui", "WARNING")
            return False
    
    async def search_and_open_channel(self, channel_identifier: str) -> bool:
        """Пошук та відкриття каналу"""
        self.log(f"Пошук каналу: {channel_identifier}")
        
        try:
            # Нормалізація ID каналу
            channel_identifier = channel_identifier.strip()
            if channel_identifier.startswith('@'):
                channel_id = channel_identifier
            else:
                channel_id = f"-{channel_identifier.lstrip('-')}" if not channel_identifier.startswith('-') else channel_identifier

            # Спроба прямого переходу
            direct_url = f'https://web.telegram.org/k/#{channel_id}'
            self.log(f"Пробуємо прямий перехід: {direct_url}")
            
            if await self.goto_with_retry(direct_url):
                await asyncio.sleep(3)
                if await self.find_element_by_selectors(self.selectors['messages_container'], timeout=10000):
                    self.log("Канал відкрито (прямий перехід)", "SUCCESS")
                    self.current_channel = channel_identifier
                    return True
                else:
                    self.log("Канал не завантажився (немає messages container)", "WARNING")

            # Альтернативний формат URL
            alt_url = f'https://web.telegram.org/a/#{channel_id}'
            self.log(f"Пробуємо альтернативний URL: {alt_url}")
            if await self.goto_with_retry(alt_url):
                await asyncio.sleep(3)
                if await self.find_element_by_selectors(self.selectors['messages_container'], timeout=10000):
                    self.log("Канал відкрито (альтернативний URL)", "SUCCESS")
                    self.current_channel = channel_identifier
                    return True

            # Fallback до пошуку
            self.log("Прямий перехід не вдався, використовуємо пошук...")
            if await self.goto_with_retry('https://web.telegram.org/k/'):
                await asyncio.sleep(2)

                # Відкриваємо пошук
                if not await self.click_by_selectors(self.selectors['search_btn'], timeout=10000):
                    self.log("Не вдалося відкрити пошук", "ERROR")
                    return False

                await asyncio.sleep(1)

                # Вводимо запит
                search_input_found = False
                for selector in self.selectors['search_input']:
                    try:
                        await self.page.wait_for_selector(selector, timeout=10000, state='visible')
                        await self.page.fill(selector, channel_identifier)
                        search_input_found = True
                        self.log(f"Введено запит: {channel_identifier}")
                        break
                    except Exception as e:
                        self.log(f"Помилка введення в {selector}: {e}", "DEBUG")
                        continue

                if not search_input_found:
                    self.log("Поле пошуку не знайдено", "ERROR")
                    return False

                await asyncio.sleep(3)  # Очікуємо результати

                # Клікаємо на результат
                if await self.click_by_selectors(self.selectors['chat_result'], timeout=10000):
                    await asyncio.sleep(3)
                    if await self.find_element_by_selectors(self.selectors['messages_container'], timeout=10000):
                        self.log("Канал знайдено через пошук", "SUCCESS")
                        self.current_channel = channel_identifier
                        return True

                self.log("Канал не знайдено в результатах пошуку", "ERROR")
                return False
            else:
                self.log("Не вдалося завантажити головну сторінку", "ERROR")
                return False

        except Exception as e:
            self.log(f"Помилка пошуку каналу: {e}", "ERROR")
            return False
    
    async def open_invite_links_section(self) -> bool:
        """Відкриття розділу запрошувальних посилань"""
        self.log("Відкриваємо розділ посилань...")
        
        try:
            if not self.page or self.page.is_closed():
                self.log("Сторінка закрита, не можу відкрити розділ посилань", "ERROR")
                return False
            
            # Клік на заголовок каналу
            if not await self.click_by_selectors(self.selectors['channel_header']):
                self.log("Не вдалося клікнути заголовок каналу", "ERROR")
                return False
            
            await asyncio.sleep(3)
            
            # Пошук та клік на Invite Links
            if not await self.click_by_selectors(self.selectors['invite_links_btn']):
                self.log("Розділ 'Invite Links' не знайдено", "ERROR")
                self.log("Можливо у вас немає прав адміністратора", "WARNING")
                return False
            
            await asyncio.sleep(3)
            
            # Перевіряємо відкриття розділу
            if await self.find_element_by_selectors(self.selectors['link_rows'], timeout=5000):
                self.log("Розділ посилань відкрито", "SUCCESS")
                return True
            else:
                self.log("Розділ не відкрився або порожній", "WARNING")
                return False
                
        except Exception as e:
            self.log(f"Помилка відкриття розділу: {e}", "ERROR")
            return False
    
    async def parse_invite_links(self) -> Dict:
        """Парсинг запрошувальних посилань"""
        self.log("Початок парсингу посилань...")
        
        links_data = {}
        
        try:
            if not self.page or self.page.is_closed():
                self.log("Сторінка закрита, не можу парсити посилання", "ERROR")
                return {}
            
            await asyncio.sleep(2)
            
            # Отримуємо всі рядки
            rows = await self.page.query_selector_all('.row, .list-item, .invite-link-row')
            total_rows = len(rows)
            
            self.log(f"Знайдено {total_rows} потенційних рядків")
            
            if total_rows == 0:
                self.log("Посилання не знайдено", "WARNING")
                return {}
            
            for i, row in enumerate(rows):
                try:
                    # Отримуємо текст
                    text = await row.inner_text()
                    text = text.strip()
                    
                    if not text or len(text) < 3:
                        continue
                    
                    # Пропускаємо службові рядки
                    skip_words = ['back', 'create', 'manage', 'settings', 'edit']
                    if any(word in text.lower() for word in skip_words):
                        continue
                    
                    self.log(f"Обробляємо рядок {i+1}/{total_rows}: {text[:40]}...")
                    
                    # Клік на рядок
                    await row.click()
                    await asyncio.sleep(2)
                    
                    # Пошук поля з посиланням
                    link_url = await self._extract_invite_link()
                    
                    if link_url:
                        self.log(f"Знайдено посилання: {link_url}")
                        
                        # Парсимо користувачів
                        users = await self._parse_link_users()
                        
                        # Зберігаємо дані
                        title = text.split('\n')[0][:50]
                        links_data[link_url] = {
                            'title': title,
                            'users': users,
                            'raw_text': text
                        }
                        
                        self.log(f"Користувачів знайдено: {len(users)}")
                    else:
                        self.log("Посилання не знайдено в рядку", "WARNING")
                    
                    # Повертаємося назад
                    await self._go_back()
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    self.log(f"Помилка обробки рядка {i}: {e}", "WARNING")
                    # Спробуємо повернутися назад
                    try:
                        await self._go_back()
                    except:
                        pass
                    continue
            
            self.log(f"Парсинг завершено. Знайдено {len(links_data)} посилань", "SUCCESS")
            return links_data
            
        except Exception as e:
            self.log(f"Критична помилка парсингу: {e}", "ERROR")
            return {}
    
    async def _extract_invite_link(self) -> Optional[str]:
        """Вилучення URL запрошувального посилання"""
        if not self.page or self.page.is_closed():
            return None
            
        for selector in self.selectors['link_input']:
            try:
                element = await self.page.query_selector(selector)
                if element:
                    value = await element.get_attribute('value')
                    if value and 't.me' in value:
                        return value.strip()
            except:
                continue
        return None
    
    async def _parse_link_users(self) -> List[Dict]:
        """Парсинг користувачів конкретного посилання"""
        users = []
        
        try:
            if not self.page or self.page.is_closed():
                return users
                
            # Селектори для користувачів
            user_selectors = [
                '.chatlist-chat',
                '.user-item', 
                '.participant-item',
                '[data-peer-id]',
                '.dialog-item'
            ]
            
            user_elements = []
            for selector in user_selectors:
                elements = await self.page.query_selector_all(selector)
                if elements:
                    user_elements = elements[:50]  # Обмежуємо
                    break
            
            for element in user_elements:
                try:
                    text = await element.inner_text()
                    if not text.strip():
                        continue
                    
                    lines = text.strip().split('\n')
                    
                    # ID користувача
                    user_id = None
                    peer_id = await element.get_attribute('data-peer-id')
                    if peer_id:
                        try:
                            user_id = int(peer_id)
                        except:
                            pass
                    
                    if not user_id:
                        # Генеруємо тимчасовий ID
                        user_id = abs(hash(text)) % 1000000
                    
                    # Дані користувача
                    user_data = {
                        'user_id': user_id,
                        'name': lines[0] if lines else 'Unknown',
                        'username': lines[1] if len(lines) > 1 and lines[1].startswith('@') else '',
                        'additional_info': lines[1] if len(lines) > 1 and not lines[1].startswith('@') else ''
                    }
                    
                    users.append(user_data)
                    
                except Exception:
                    continue
        
        except Exception:
            pass
        
        return users
    
    async def _go_back(self):
        """Повернення назад"""
        await self.click_by_selectors(self.selectors['back_btn'])
    
    async def save_to_database(self, links_data: Dict) -> Tuple[int, int]:
        """Збереження в базу даних"""
        self.log("Збереження в базу даних...")
        
        if not links_data:
            return 0, 0
        
        try:
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            links_saved = 0
            users_updated = 0
            
            for url, data in links_data.items():
                try:
                    # Зберігаємо посилання
                    cursor.execute('''
                        INSERT OR REPLACE INTO invite_links 
                        (link, title, created_date, is_active, users_in_db)
                        VALUES (?, ?, ?, 1, ?)
                    ''', (
                        url,
                        data['title'],
                        datetime.now().isoformat(),
                        len(data['users'])
                    ))
                    links_saved += 1
                    
                    # Оновлюємо користувачів
                    for user in data['users']:
                        cursor.execute('''
                            UPDATE users SET invite_link = ? 
                            WHERE user_id = ?
                        ''', (url, user['user_id']))
                        
                        if cursor.rowcount > 0:
                            users_updated += 1
                    
                    self.log(f"Збережено: {data['title']} ({len(data['users'])} користувачів)")
                    
                except Exception as e:
                    self.log(f"Помилка збереження {url}: {e}", "WARNING")
                    continue
            
            conn.commit()
            conn.close()
            
            self.log(f"Збереження завершено: {links_saved} посилань, {users_updated} користувачів", "SUCCESS")
            return links_saved, users_updated
            
        except Exception as e:
            self.log(f"Помилка бази даних: {e}", "ERROR")
            return 0, 0
    
    async def parse_single_channel(self, channel: str) -> bool:
        """Парсинг одного каналу"""
        self.log(f"🔍 Обробка каналу: {channel}")
        
        try:
            # Пошук та відкриття каналу
            if not await self.search_and_open_channel(channel):
                self.log(f"Не вдалося знайти канал: {channel}", "ERROR")
                return False
            
            # Відкриття розділу посилань
            if not await self.open_invite_links_section():
                self.log(f"Не вдалося відкрити розділ посилань: {channel}", "ERROR")
                return False
            
            # Парсинг посилань
            links_data = await self.parse_invite_links()
            if not links_data:
                self.log(f"Не знайдено посилань у каналі: {channel}", "WARNING")
                return True  # Все одно успішно, просто пустий канал
            
            # Збереження в базу
            links_count, users_count = await self.save_to_database(links_data)
            
            self.log(f"✅ Канал {channel} оброблено: {links_count} посилань, {users_count} користувачів", "SUCCESS")
            return True
            
        except Exception as e:
            self.log(f"❌ Помилка обробки каналу {channel}: {e}", "ERROR")
            return False
    
    async def parse_multiple_channels(self, channels: List[str]) -> Dict[str, bool]:
        """Парсинг кількох каналів"""
        results = {}
        
        self.log(f"🚀 Початок парсингу {len(channels)} каналів")
        
        for i, channel in enumerate(channels):
            self.log(f"📊 Прогрес: {i+1}/{len(channels)}")
            
            success = await self.parse_single_channel(channel)
            results[channel] = success
            
            # Пауза між каналами (щоб не було забанення)
            if i < len(channels) - 1:
                self.log(f"⏸️ Пауза 5 секунд перед наступним каналом...")
                await asyncio.sleep(5)
        
        # Статистика
        successful = sum(1 for result in results.values() if result)
        self.log(f"🎯 Результат: {successful}/{len(channels)} каналів успішно оброблено", "SUCCESS")
        
        return results
    
    async def cleanup(self):
        """Правильне закриття ресурсів"""
        self.log("Закриття ресурсів...")
        try:
            if self.page and not self.page.is_closed():
                await self.page.close()
                self.page = None
            if self.context:
                try:
                    await self.context.close()
                except Exception:
                    pass  # Context може бути вже закритий
                self.context = None
            if self.browser and self.browser.is_connected():
                await self.browser.close()
                self.browser = None
            if self.playwright:
                await self.playwright.stop()
                self.playwright = None
            self.log("Ресурси закрито", "SUCCESS")
        except Exception as e:
            self.log(f"Помилка закриття: {e}", "WARNING")

# Головні функції
async def run_parser(channels: List[str], headless: bool = True, debug: bool = True) -> Dict[str, bool]:
    """Запуск парсера для списку каналів"""
    async with TelegramWebParser(headless=headless, debug=debug) as parser:
        
        # Етап 1: Авторизація
        if not await parser.login_to_telegram():
            parser.log("Помилка авторизації", "ERROR")
            return {channel: False for channel in channels}
        
        # Етап 2: Парсинг каналів
        results = await parser.parse_multiple_channels(channels)
        
        parser.log("=" * 50)
        parser.log("🎉 ПАРСИНГ ЗАВЕРШЕНО", "SUCCESS")
        
        successful = sum(1 for result in results.values() if result)
        parser.log(f"📊 Успішно оброблено: {successful}/{len(channels)} каналів")
        parser.log("=" * 50)
        
        return results

def check_requirements():
    """Перевірка системних вимог"""
    print("🔧 Перевірка системних вимог...")
    
    # Python версія
    python_version = sys.version_info
    if python_version.major < 3 or python_version.minor < 8:
        print(f"❌ Потрібен Python 3.8+, знайдено {python_version.major}.{python_version.minor}")
        return False
    print(f"✅ Python {python_version.major}.{python_version.minor}")
    
    # Playwright
    if not PLAYWRIGHT_OK:
        print(f"❌ Playwright не встановлено: {PLAYWRIGHT_ERROR}")
        print("   Встановіть: pip install playwright && playwright install chromium")
        return False
    print("✅ Playwright готовий")
    
    # База даних
    if os.path.exists(DATABASE_PATH):
        print(f"✅ База даних знайдена: {DATABASE_PATH}")
    else:
        print(f"⚠️ База даних не знайдена: {DATABASE_PATH}")
        print("   Створіть: python database_migration.py")
    
    return True

async def main():
    """Головна функція"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Покращений Telegram Web парсер',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Приклади використання:
  python improved_web_parser.py --channel @telegram
  python improved_web_parser.py --channels @telegram @github
  python improved_web_parser.py --channels-file channels.txt
  python improved_web_parser.py --gui  # Для першої авторизації
        """
    )
    
    parser.add_argument('--channel', type=str, 
                       help='ID каналу (-1001234567890) або @username')
    parser.add_argument('--channels', type=str, nargs='+',
                       help='Список каналів для парсингу')
    parser.add_argument('--channels-file', type=str,
                       help='Файл зі списком каналів (по одному на рядок)')
    parser.add_argument('--gui', action='store_true',
                       help='Показати браузер (не headless)')
    parser.add_argument('--quiet', action='store_true',
                       help='Мінімум логування')
    
    args = parser.parse_args()
    
    print("🚀 ПОКРАЩЕНИЙ TELEGRAM WEB ПАРСЕР")
    print("=" * 50)
    
    # Перевірка вимог
    if not check_requirements():
        return 1
    
    # Отримуємо список каналів
    channels = []
    
    if args.channels:
        channels = args.channels
    elif args.channel:
        channels = [args.channel]
    elif args.channels_file:
        try:
            with open(args.channels_file, 'r') as f:
                channels = [line.strip() for line in f if line.strip()]
        except Exception as e:
            print(f"❌ Помилка читання файлу: {e}")
            return 1
    elif CHANNELS_LIST:
        channels = CHANNELS_LIST
    elif CHANNEL_ID:
        channels = [str(CHANNEL_ID)]
    else:
        # Запит у користувача
        input_text = input("🔍 Введіть канали через пробіл або @username: ").strip()
        if input_text:
            channels = input_text.split()
        else:
            print("❌ Канали не вказано")
            return 1
    
    if not channels:
        print("❌ Список каналів порожній")
        return 1
    
    # Налаштування
    headless = not args.gui
    debug = not args.quiet
    
    print(f"🎯 Канали для парсингу: {len(channels)}")
    for i, channel in enumerate(channels[:5]):  # Показуємо перші 5
        print(f"   {i+1}. {channel}")
    if len(channels) > 5:
        print(f"   ... і ще {len(channels) - 5} каналів")
    
    print(f"🖥️ Режим браузера: {'headless' if headless else 'з GUI'}")
    print(f"📝 Логування: {'мінімальне' if args.quiet else 'повне'}")
    print()
    
    # Запуск парсингу
    try:
        results = await run_parser(channels, headless=headless, debug=debug)
        
        # Вивід результатів
        print("\n📋 РЕЗУЛЬТАТИ ПАРСИНГУ:")
        print("=" * 40)
        for channel, success in results.items():
            status = "✅ УСПІХ" if success else "❌ НЕВДАЧА"
            print(f"{status}: {channel}")
        
        successful = sum(1 for result in results.values() if result)
        print(f"\n🎯 Підсумок: {successful}/{len(channels)} успішно")
        
        return 0 if successful > 0 else 1
        
    except KeyboardInterrupt:
        print("\n⚠️ Парсинг перервано користувачем")
        return 1
    except Exception as e:
        print(f"\n❌ Критична помилка: {e}")
        if debug:
            import traceback
            traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)