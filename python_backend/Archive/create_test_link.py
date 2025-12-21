# create_test_link.py - Створення тестового посилання в Test Analytics каналі
import asyncio
from datetime import datetime, timedelta
from telethon import TelegramClient
from telethon.tl.functions.messages import ExportChatInviteRequest
from config import API_ID, API_HASH, PHONE

async def create_test_invite_link():
    """Створення тестового посилання в Test Analytics каналі"""
    print("🔗 Створення тестового посилання...")
    
    client = TelegramClient('session', API_ID, API_HASH)
    await client.start(phone=lambda: PHONE)
    
    try:
        # ID каналу Test Analytics з результатів
        test_channel_id = 3069516237
        
        # Отримуємо канал
        channel = await client.get_entity(test_channel_id)
        print(f"📢 Канал: {channel.title}")
        
        # Створюємо invite link з назвою та лімітом
        result = await client(ExportChatInviteRequest(
            peer=channel,
            title="Flutter Test Link",
            expire_date=datetime.now() + timedelta(days=30),  # 30 днів
            usage_limit=100,  # 100 використань
            request_needed=False
        ))
        
        print(f"✅ Створено посилання: {result.link}")
        print(f"📝 Назва: Flutter Test Link")
        print(f"👥 Ліміт: 100 використань")
        print(f"⏰ Діє до: {(datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')}")
        
        return result.link
        
    except Exception as e:
        print(f"❌ Помилка створення посилання: {e}")
        return None
        
    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(create_test_invite_link())