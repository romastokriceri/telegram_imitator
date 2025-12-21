# find_my_channels.py - Знаходження каналів де ти адмін
import asyncio
from telethon import TelegramClient
from telethon.tl.types import Channel, Chat
from config import API_ID, API_HASH, PHONE

async def find_my_channels():
    """Знаходження всіх каналів де користувач є адміном"""
    print("🔍 Пошук твоїх каналів...")
    
    client = TelegramClient('session', API_ID, API_HASH)
    
    try:
        await client.start(phone=lambda: PHONE)
        print("✅ Підключено")
        
        # Отримуємо всі діалоги
        dialogs = await client.get_dialogs()
        
        channels = []
        for dialog in dialogs:
            entity = dialog.entity
            
            # Фільтруємо тільки канали та групи
            if isinstance(entity, (Channel, Chat)):
                try:
                    # Перевіряємо чи є адміном
                    permissions = await client.get_permissions(entity)
                    
                    if permissions.is_admin:
                        # Для приватних каналів використовуємо ID
                        identifier = f"@{entity.username}" if entity.username else entity.id
                        
                        channel_info = {
                            'title': entity.title,
                            'identifier': identifier,
                            'id': entity.id,
                            'type': 'Канал' if entity.broadcast else 'Група',
                            'members': getattr(entity, 'participants_count', 'Невідомо'),
                            'private': not entity.username
                        }
                        channels.append(channel_info)
                        
                except Exception as e:
                    # Пропускаємо канали де немає доступу
                    continue
        
        if channels:
            print(f"\n📋 Знайдено {len(channels)} каналів/груп де ти адмін:")
            for i, ch in enumerate(channels, 1):
                print(f"\n{i}. {ch['title']}")
                print(f"   Ідентифікатор: {ch['identifier']}")
                print(f"   ID: {ch['id']}")
                print(f"   Тип: {ch['type']}")
                print(f"   Учасників: {ch['members']}")
                print(f"   Приватний: {'Так' if ch['private'] else 'Ні'}")
                
            print(f"\n💡 Оновити config.py:")
            first_channel = channels[0]
            print(f"CHANNEL_USERNAME = {first_channel['identifier']}  # Для першого каналу")
            if isinstance(first_channel['identifier'], int):
                print("# Для приватного каналу використовуємо ID (число без лапок)")
                print(f"CHANNEL_USERNAME = {first_channel['identifier']}")
            else:
                print(f"CHANNEL_USERNAME = '{first_channel['identifier']}'  # Публічний канал")
            
        else:
            print("❌ Не знайдено каналів де ти адмін")
            print("💡 Створи тестовий канал:")
            print("   1. Відкрий Telegram")
            print("   2. Нова група → Канал")
            print("   3. Встанови username (наприклад @test_analytics_channel)")
            print("   4. Зроби публічним")
            
    except Exception as e:
        print(f"❌ Помилка: {e}")
    finally:
        await client.disconnect()

async def main():
    await find_my_channels()

if __name__ == "__main__":
    asyncio.run(main())