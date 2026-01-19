# fixed_ultimate_parser.py - Виправлена версія без threading
import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass, asdict
from playwright.async_api import async_playwright, Page
from telethon import TelegramClient
from telethon.tl.functions.channels import GetAdminedPublicChannelsRequest
from config import API_ID, API_HASH, PHONE

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
    timestamp: str = ""

class TelegramParser:
    def __init__(self, headless: bool = False):
        self.headless = headless
        # ВИПРАВЛЕННЯ 1: Використовуємо готову сесію без повторної авторизації
        self.client = TelegramClient('userbot_session', API_ID, API_HASH)
        self.results_dir = Path("parsed_results")
        self.results_dir.mkdir(exist_ok=True)
        self.session_dir = Path("telegram_web_session")
        self.session_dir.mkdir(exist_ok=True)
        self.channels_data = []
        self.admin_channels = []
        self.page: Optional[Page] = None

    async def get_admin_channels(self):
        """Отримати канали де ти адмін"""
        print("🔍 Отримання admin каналів...")
        try:
            result = await self.client(GetAdminedPublicChannelsRequest())
            for chat in result.chats:
                self.admin_channels.append({
                    'title': chat.title,
                    'username': getattr(chat, 'username', None),
                    'participants_count': getattr(chat, 'participants_count', 0),
                    'id': chat.id
                })
            print(f"✅ Знайдено {len(self.admin_channels)} каналів")
            for ch in self.admin_channels:
                print(f"  - {ch['title']}")
        except Exception as e:
            print(f"❌ Помилка: {e}")
            logger.error(f"Error: {e}")

    async def wait_for_telegram(self, timeout=60):
        """ВИПРАВЛЕННЯ 2: Кращий wait для Telegram Web"""
        print("⏳ Чекаємо завантаження Telegram Web...")
        
        # Спочатку чекаємо базовий елемент
        try:
            await self.page.wait_for_selector(
                '.chatlist, #auth-pages, body',
                timeout=timeout * 1000,
                state='attached'
            )
            print("✅ Сторінка завантажена")
        except Exception as e:
            print(f"⚠️ Timeout: {e}")
            return False
        
        # Чекаємо поки зникне loader
        try:
            await self.page.wait_for_function(
                "document.querySelector('.preloader-container') === null",
                timeout=30000
            )
            print("✅ Preloader зник")
        except:
            pass
        
        # Додатково чекаємо chatlist
        await asyncio.sleep(5)  # Жорстка пауза
        
        # Перевірка чи є chat list
        chat_list = await self.page.query_selector('.chatlist')
        if chat_list:
            print("✅ Chat list знайдено")
            return True
        
        # Якщо немає - можливо треба логін
        auth_page = await self.page.query_selector('#auth-pages')
        if auth_page:
            print("⚠️ Потрібна авторизація в Telegram Web")
            print("Увійди вручну в браузері та натисни Enter тут...")
            input("Натисни Enter після входу >>> ")
            await asyncio.sleep(3)
            return await self.wait_for_telegram(30)
        
        return False

    async def parse_single_channel_manual(self):
        """ВИПРАВЛЕННЯ 3: Спрощений мануальний парсинг"""
        print("\n📋 ІНСТРУКЦІЯ:")
        print("1. Відкрий потрібний канал в Telegram Web")
        print("2. Натисни на назву каналу (зверху)")
        print("3. Натисни 'Edit' / 'Редагувати'")
        print("4. Натисни 'Invite links' / 'Запрошувальні посилання'")
        print("5. Поверніся сюди та натисни Enter")
        
        input("\nНатисни Enter коли готово >>> ")
        
        # Чекаємо на сторінку з посиланнями
        await asyncio.sleep(2)
        
        # Шукаємо посилання з "joined"
        links = await self.page.query_selector_all("div:has-text('joined')")
        print(f"Знайдено {len(links)} посилань")
        
        channel_data = ChannelData(
            name="Manual Channel",
            username=None,
            total_subscribers=0,
            invite_links=[],
            timestamp=datetime.now().isoformat()
        )
        
        for idx, link in enumerate(links):
            print(f"\n📎 Посилання {idx + 1}/{len(links)}")
            print("Клікни на посилання в браузері та натисни Enter тут...")
            input("Enter >>> ")
            
            await asyncio.sleep(2)
            
            # Отримуємо кількість
            count_elem = await self.page.query_selector("span:has-text('joined')")
            count = 0
            if count_elem:
                text = await count_elem.text_content()
                try:
                    count = int(text.split()[0])
                except:
                    pass
            
            # Отримуємо користувачів
            users = []
            user_elems = await self.page.query_selector_all('.selector-user')
            for user_elem in user_elems[:10]:  # Перші 10
                name = await user_elem.text_content()
                users.append(Subscriber(username="", name=name.strip()))
            
            channel_data.invite_links.append(InviteLink(
                url=f"Link_{idx + 1}",
                subscribers_count=count,
                subscribers=users
            ))
            
            print(f"✅ {count} користувачів, зібрано {len(users)}")
            print("Поверніся назад (кнопка '<') та натисни Enter для наступного посилання")
            input("Enter >>> ")
        
        self.channels_data.append(channel_data)
        await self.save_results()

    async def save_results(self):
        """Зберегти результати"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.results_dir / f"channels_{timestamp}.json"
        
        data = {
            'parsed_at': datetime.now().isoformat(),
            'total_channels': len(self.channels_data),
            'channels': [asdict(ch) for ch in self.channels_data]
        }
        
        with filename.open('w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Збережено: {filename}")
        print(f"📊 Каналів: {len(self.channels_data)}")

    async def run(self):
        """Основний запуск"""
        async with async_playwright() as p:
            try:
                # ВИПРАВЛЕННЯ 4: Запуск Telethon БЕЗ phone input
                print("🔑 Підключення Telethon...")
                await self.client.connect()
                
                if not await self.client.is_user_authorized():
                    print("❌ Сесія недійсна. Спочатку запусти telegram_sync.py для авторизації")
                    return
                
                me = await self.client.get_me()
                print(f"✅ Увійшов як: {me.first_name}")
                
                await self.get_admin_channels()
                
                # Запуск браузера
                print("\n🌐 Запуск Chrome...")
                self.context = await p.chromium.launch_persistent_context(
                    user_data_dir=str(self.session_dir),
                    headless=self.headless,
                    viewport={'width': 1280, 'height': 720},
                    timeout=120000
                )
                
                self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
                
                print("📂 Відкриваємо Telegram Web...")
                await self.page.goto('https://web.telegram.org/k/', wait_until='domcontentloaded', timeout=60000)
                
                if await self.wait_for_telegram():
                    await self.parse_single_channel_manual()
                else:
                    print("❌ Telegram Web не завантажився")
                
            except Exception as e:
                print(f"❌ Критична помилка: {e}")
                logger.error(f"Error: {e}", exc_info=True)
            finally:
                if hasattr(self, 'context'):
                    await self.context.close()
                if self.client.is_connected():
                    await self.client.disconnect()

async def main():
    print("🚀 Telegram Parser - Manual Mode")
    parser = TelegramParser(headless=False)
    await parser.run()

if __name__ == "__main__":
    asyncio.run(main())
