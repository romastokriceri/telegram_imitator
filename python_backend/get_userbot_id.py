# get_userbot_id.py - Отримання ID userbot
import asyncio
from telethon import TelegramClient
from config import *

async def get_userbot_id():
    """Отримання ID userbot"""
    client = TelegramClient('temp_session', API_ID, API_HASH)
    
    try:
        await client.start(phone=lambda: PHONE)
        me = await client.get_me()
        
        print(f"Userbot ID: {me.id}")
        print(f"Name: {me.first_name} {me.last_name or ''}")
        print(f"Username: @{me.username or 'no_username'}")
        
        return me.id
        
    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(get_userbot_id())