# find_my_channel.py - Знайди ПРАВИЛЬНИЙ ID каналу
import asyncio
from telethon import TelegramClient
from config import API_ID, API_HASH, PHONE

async def find_channels():
    client = TelegramClient('session', API_ID, API_HASH)
    await client.start(phone=lambda: PHONE)
    
    print("🔍 Шукаю твої канали/групи з admin правами:\n")
    
    me = await client.get_me()
    
    async for dialog in client.iter_dialogs():
        if dialog.is_channel or dialog.is_group:
            try:
                perms = await client.get_permissions(dialog.entity, me)
                if perms.is_admin or perms.is_creator:
                    print(f"📢 {dialog.title}")
                    print(f"   ID: {dialog.entity.id}")
                    if dialog.entity.username:
                        print(f"   Username: @{dialog.entity.username}")
                    print(f"   Type: {'Channel' if dialog.is_channel else 'Group'}")
                    print(f"   Admin: {'✅ Creator' if perms.is_creator else '✅ Admin'}")
                    print()
            except:
                continue
    
    await client.disconnect()

asyncio.run(find_channels())