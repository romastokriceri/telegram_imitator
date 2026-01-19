# quick_channel_info.py - Швидке отримання інформації про канал
import asyncio
from telethon import TelegramClient
from telethon.tl.types import Channel

from config import API_ID, API_HASH, PHONE


async def get_channel_info():
    """Швидке отримання ID та інформації про всі доступні канали"""
    client = TelegramClient('quick_info_session', API_ID, API_HASH)
    await client.start(phone=lambda: PHONE)
    
    try:
        me = await client.get_me()
        print(f"👤 Ваш акаунт: {me.first_name} (@{me.username or 'без username'})")
        print(f"🆔 Ваш ID: {me.id}\n")
        
        print("🔍 Пошук каналів та супергруп...\n")
        print(f"{'='*100}")
        print(f"{'Назва':<30} {'ID':<20} {'Username':<25} {'Статус':<20}")
        print(f"{'='*100}")
        
        admin_channels = []
        member_channels = []
        
        async for dialog in client.iter_dialogs():
            if dialog.is_channel or dialog.is_group:
                entity = dialog.entity
                if not isinstance(entity, Channel):
                    continue
                
                # Отримуємо повний ID
                channel_id = entity.id
                full_id = -1000000000000 - channel_id if channel_id > 0 else channel_id
                
                # Отримуємо username
                username = f"@{entity.username}" if entity.username else "приватний"
                
                # Перевіряємо права
                try:
                    perms = await client.get_permissions(entity, me)
                    if perms.is_creator:
                        status = "👑 Творець"
                        admin_channels.append(entity)
                    elif perms.is_admin:
                        status = "⚡ Адмін"
                        admin_channels.append(entity)
                    else:
                        status = "👤 Учасник"
                        member_channels.append(entity)
                except:
                    status = "❓ Невідомо"
                
                # Виводимо інформацію
                name = entity.title[:28] + ".." if len(entity.title) > 30 else entity.title
                print(f"{name:<30} {full_id:<20} {username:<25} {status:<20}")
        
        print(f"{'='*100}")
        print(f"\n📊 Статистика:")
        print(f"   👑 Каналів де ви адмін/творець: {len(admin_channels)}")
        print(f"   👤 Каналів де ви учасник: {len(member_channels)}")
        print(f"   📝 Всього каналів: {len(admin_channels) + len(member_channels)}")
        
        # Додаткова інформація про admin канали
        if admin_channels:
            print(f"\n{'='*100}")
            print(f"🔑 КАНАЛИ ДЛЯ ПАРСИНГУ (де ви адмін):")
            print(f"{'='*100}")
            
            for ch in admin_channels:
                full_id = -1000000000000 - ch.id if ch.id > 0 else ch.id
                print(f"\n📢 {ch.title}")
                print(f"   ID для команди: {full_id}")
                print(f"   Username: @{ch.username}" if ch.username else "   Username: приватний")
                print(f"   Учасників: {ch.participants_count if hasattr(ch, 'participants_count') else 'невідомо'}")
                print(f"\n   Команда для парсингу:")
                print(f"   python admin_log_parser.py --channel {full_id}")
        
        print(f"\n{'='*100}")
        
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(get_channel_info())
