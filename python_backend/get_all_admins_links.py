# get_all_admins_links.py - Отримати посилання від ВСІХ адмінів
import asyncio
from telethon import TelegramClient
from telethon.tl.functions.messages import GetExportedChatInvitesRequest
from telethon.tl.functions.channels import GetParticipantsRequest
from telethon.tl.types import ChannelParticipantsAdmins
from config import API_ID, API_HASH, PHONE

async def get_all_admins_links():
    """Отримати invite links від ВСІХ адмінів каналу"""
    print("🔍 Отримуємо invite links від ВСІХ адмінів...")
    
    client = TelegramClient('session', API_ID, API_HASH)
    await client.start(phone=lambda: PHONE)
    
    me = await client.get_me()
    print(f"👤 Мій ID: {me.id}")
    print("-" * 50)
    
    try:
        # Тестуємо на каналі ALT.KOД [Vladimyr] (найбільше посилань)
        channel_id = 2406221017
        entity = await client.get_entity(channel_id)
        print(f"📢 Канал: {entity.title}")
        
        # 1. ОТРИМУЄМО ВСІХ АДМІНІВ КАНАЛУ
        print(f"\n👮 Отримуємо список адмінів...")
        
        admins_result = await client(GetParticipantsRequest(
            channel=entity,
            filter=ChannelParticipantsAdmins(),
            offset=0,
            limit=100,
            hash=0
        ))
        
        print(f"📝 Знайдено {len(admins_result.users)} адмінів:")
        all_admins = []
        
        for admin in admins_result.users:
            if not admin.deleted:  # Пропускаємо видалені акаунти
                status = "🎯 ТИ" if admin.id == me.id else f"👤 ID:{admin.id}"
                name = f"{admin.first_name or ''} {admin.last_name or ''}".strip()
                username = f"@{admin.username}" if admin.username else "немає username"
                
                print(f"  {status} {name} ({username})")
                all_admins.append(admin)
        
        print(f"\n🔗 ОТРИМУЄМО INVITE LINKS ВІД КОЖНОГО АДМІНА:")
        
        all_links = []
        
        # 2. ДЛЯ КОЖНОГО АДМІНА ОТРИМУЄМО ЙОГО ПОСИЛАННЯ
        for admin in all_admins:
            admin_name = f"{admin.first_name or ''} {admin.last_name or ''}".strip()
            admin_username = f"@{admin.username}" if admin.username else f"ID:{admin.id}"
            
            print(f"\n👤 Адмін: {admin_name} ({admin_username})")
            
            try:
                # Запитуємо посилання конкретного адміна
                invites = await client(GetExportedChatInvitesRequest(
                    peer=entity,
                    admin_id=admin.id,
                    limit=50
                ))
                
                admin_links = len(invites.invites)
                print(f"  📝 Знайдено {admin_links} посилань:")
                
                for invite in invites.invites:
                    title = getattr(invite, 'title', 'Без назви')
                    link = invite.link
                    date = invite.date.strftime('%Y-%m-%d %H:%M')
                    usage = getattr(invite, 'usage', 0) or 0
                    
                    is_mine = admin.id == me.id
                    status = "✅ МОЄ" if is_mine else "❌ ЧУЖЕ"
                    
                    print(f"    {status} {title}")
                    print(f"        🔗 {link[:40]}...")
                    print(f"        📅 {date} | 👥 {usage} використань")
                    
                    # Зберігаємо для загальної статистики
                    all_links.append({
                        'link': link,
                        'title': title, 
                        'creator_id': admin.id,
                        'creator_name': admin_name,
                        'creator_username': admin.username,
                        'is_mine': is_mine,
                        'usage': usage,
                        'date': date
                    })
                    
            except Exception as e:
                print(f"  ❌ Помилка отримання посилань: {e}")
        
        # 3. ПІДСУМОК
        print(f"\n" + "="*50)
        print(f"📊 ЗАГАЛЬНА СТАТИСТИКА:")
        
        my_links = [link for link in all_links if link['is_mine']]
        other_links = [link for link in all_links if not link['is_mine']]
        
        print(f"  ✅ Моїх посилань: {len(my_links)}")
        print(f"  ❌ Чужих посилань: {len(other_links)}")
        print(f"  📝 Всього посилань: {len(all_links)}")
        
        if other_links:
            print(f"\n👥 ЧУЖІ ПОСИЛАННЯ:")
            for link in other_links:
                print(f"  🔗 {link['title']} - від {link['creator_name']}")
        
        return all_links
        
    except Exception as e:
        print(f"❌ Загальна помилка: {e}")
        return []
        
    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(get_all_admins_links())