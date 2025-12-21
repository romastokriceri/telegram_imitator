# test_members_parsing.py - Тестування парсингу підписників
import asyncio
from telegram_userbot import TelegramUserbot
from database_migration import migrate_database
from config import *

async def test_members_parsing():
    """Тестування парсингу підписників каналу"""
    print("👥 Тестування парсингу підписників...")
    
    # Міграція БД
    migrate_database()
    
    userbot = TelegramUserbot()
    
    try:
        # Підключення
        await userbot.client.start(phone=lambda: PHONE)
        channel_identifier = CHANNEL_ID if not CHANNEL_USERNAME else CHANNEL_USERNAME
        userbot.channel_entity = await userbot.client.get_entity(channel_identifier)
        
        channel_name = getattr(userbot.channel_entity, 'title', 'Невідомий канал')
        print(f"✅ Підключено до каналу: {channel_name}")
        
        # Тест 1: Парсинг перших 50 підписників
        print(f"\n1️⃣ Парсинг перших 50 підписників...")
        members = await userbot.get_channel_members(limit=50)
        
        if members:
            print(f"   Отримано {len(members)} користувачів")
            
            # Показуємо декілька прикладів
            for i, member in enumerate(members[:5]):
                name = f"{member['first_name']} {member['last_name']}".strip()
                username = f"@{member['username']}" if member['username'] else "Без username"
                avatar = "✅ Є аватарка" if member['avatar_path'] else "❌ Немає аватарки"
                premium = "⭐ Premium" if member['is_premium'] else ""
                bot = "🤖 Бот" if member['is_bot'] else "👤 Користувач"
                
                print(f"   {i+1}. {name} ({username}) - {bot} {premium}")
                print(f"      {avatar}")
        
        # Тест 2: Збереження в базу
        print(f"\n2️⃣ Збереження в базу даних...")
        await userbot.save_members_to_db(members)
        
        print(f"\n✅ Тестування завершено!")
        
    except Exception as e:
        print(f"❌ Помилка тестування: {e}")
    finally:
        await userbot.client.disconnect()

if __name__ == "__main__":
    asyncio.run(test_members_parsing())