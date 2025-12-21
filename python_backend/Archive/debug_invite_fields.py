# debug_invite_fields.py
import asyncio
from telethon import TelegramClient
from telethon.tl.functions.messages import GetExportedChatInvitesRequest
from config import API_ID, API_HASH, PHONE

async def debug_invite_fields():
    print("🔍 Діагностика invite links...")
    
    client = TelegramClient('session', API_ID, API_HASH)
    await client.start(phone=lambda: PHONE)
    
    try:
        me = await client.get_me()
        print(f"👤 Мій ID: {me.id}")
        
        # Канал ALT.KOД [Vladimyr]
        channel = await client.get_entity(2406221017)
        print(f"📢 Канал: {channel.title}")
        
        # Отримуємо ВСІ посилання
        invites = await client(GetExportedChatInvitesRequest(
            peer=channel,
            admin_id=None,  # ВСІ адміни
            limit=5
        ))
        
        print(f"\n🔗 Знайдено {len(invites.invites)} посилань:")
        
        for i, invite in enumerate(invites.invites, 1):
            print(f"\n--- ПОСИЛАННЯ #{i} ---")
            print(f"Title: {getattr(invite, 'title', 'Без назви')}")
            print(f"Link: {invite.link[:30]}...")
            
            # Шукаємо поля з ID
            attrs = dir(invite)
            for attr in attrs:
                if 'id' in attr.lower() and not attr.startswith('_'):
                    try:
                        value = getattr(invite, attr)
                        if isinstance(value, int):
                            status = "🎯 МІЙ" if value == me.id else f"👤 ID:{value}"
                            print(f"  {attr}: {status}")
                    except:
                        pass
                        
    except Exception as e:
        print(f"❌ Помилка: {e}")
        
    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(debug_invite_fields())