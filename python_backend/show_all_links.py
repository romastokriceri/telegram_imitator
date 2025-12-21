# show_all_links.py - Показати ВСІ invite links включаючи від інших адмінів
import asyncio
from telethon import TelegramClient
from telethon.tl.functions.messages import GetExportedChatInvitesRequest
from config import API_ID, API_HASH, PHONE

async def show_all_links():
    """Показати ВСІ invite links від усіх адмінів"""
    print("🔍 Показуємо ВСІ invite links...")
    
    client = TelegramClient('session', API_ID, API_HASH)
    await client.start(phone=lambda: PHONE)
    
    me = await client.get_me()
    print(f"👤 Мій ID: {me.id}")
    print("-" * 50)
    
    # Канали для перевірки
    channels = [
        (1867858469, "Kirill Volkov | TRADE"),
        (3069516237, "Test Analytics"), 
        (2406221017, "ALT.KOД [Vladimyr]")
    ]
    
    try:
        for channel_id, channel_name in channels:
            print(f"\n📢 Канал: {channel_name} (ID: {channel_id})")
            
            try:
                entity = await client.get_entity(channel_id)
                
                # Спробуємо отримати ВСІ посилання (не тільки мої)
                try:
                    # Метод 1: без admin_id
                    invites = await client(GetExportedChatInvitesRequest(
                        peer=entity,
                        limit=50
                    ))
                    print(f"  📝 Метод 1 (без admin_id): {len(invites.invites)} посилань")
                    
                except Exception as e1:
                    print(f"  ❌ Метод 1 помилка: {e1}")
                    try:
                        # Метод 2: з моїм admin_id  
                        invites = await client(GetExportedChatInvitesRequest(
                            peer=entity,
                            admin_id=me,
                            limit=50
                        ))
                        print(f"  📝 Метод 2 (мій admin_id): {len(invites.invites)} посилань")
                    except Exception as e2:
                        print(f"  ❌ Метод 2 помилка: {e2}")
                        continue
                
                # Аналізуємо кожне посилання
                for i, invite in enumerate(invites.invites, 1):
                    title = getattr(invite, 'title', 'Без назви')
                    link = invite.link
                    date = invite.date.strftime('%Y-%m-%d %H:%M')
                    
                    # Шукаємо поле з creator ID
                    creator_info = "❓ Невідомо"
                    
                    # Перевіряємо різні поля
                    for field in ['admin_id', 'creator_id', 'user_id']:
                        if hasattr(invite, field):
                            creator_id = getattr(invite, field)
                            if creator_id:
                                if creator_id == me.id:
                                    creator_info = f"✅ МОЄ ({creator_id})"
                                else:
                                    creator_info = f"❌ ЧУЖЕ ({creator_id})"
                                break
                    
                    print(f"    #{i} {creator_info} {title}")
                    print(f"        🔗 {link[:40]}...")
                    print(f"        📅 {date}")
                    
                    # Показуємо всі ID поля для дебагу
                    id_fields = {}
                    for attr in dir(invite):
                        if 'id' in attr.lower() and not attr.startswith('_'):
                            try:
                                value = getattr(invite, attr)
                                if isinstance(value, int):
                                    id_fields[attr] = value
                            except:
                                pass
                    
                    if id_fields:
                        print(f"        🔍 ID поля: {id_fields}")
                    print()
                        
            except Exception as e:
                print(f"  ❌ Помилка каналу: {e}")
                
    except Exception as e:
        print(f"❌ Загальна помилка: {e}")
        
    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(show_all_links())