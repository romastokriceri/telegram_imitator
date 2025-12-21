# diagnostic_script.py - Перевірка каналів та посилань
import asyncio
from telethon import TelegramClient
from telethon.tl.functions.channels import GetAdminedPublicChannelsRequest
from telethon.tl.functions.messages import GetExportedChatInvitesRequest
from telethon.tl.types import ChannelParticipantAdmin, ChannelParticipantCreator
from config import API_ID, API_HASH, PHONE

async def diagnose_channels_and_links():
    """Діагностика каналів та посилань"""
    print("🔍 Запуск діагностики...")
    
    client = TelegramClient('session', API_ID, API_HASH)
    await client.start(phone=lambda: PHONE)
    
    me = await client.get_me()
    print(f"👤 Поточний користувач: {me.first_name} (@{me.username}) ID: {me.id}")
    print("-" * 50)
    
    # 1. Публічні канали де користувач адмін
    print("📢 ПУБЛІЧНІ КАНАЛИ (GetAdminedPublicChannels):")
    try:
        public_channels = await client(GetAdminedPublicChannelsRequest())
        if public_channels.chats:
            for chat in public_channels.chats:
                print(f"  ✅ {chat.title} (@{chat.username}) ID: {chat.id}")
        else:
            print("  ❌ Публічних каналів не знайдено")
    except Exception as e:
        print(f"  ❌ Помилка: {e}")
    
    print()
    
    # 2. Всі діалоги - шукаємо канали/групи
    print("💬 ВСІ ДІАЛОГИ (пошук каналів/груп):")
    admin_channels = []
    
    async for dialog in client.iter_dialogs():
        entity = dialog.entity
        
        # Перевіряємо чи це канал або супергрупа
        if hasattr(entity, 'megagroup') or hasattr(entity, 'broadcast'):
            try:
                # Отримуємо права користувача в цьому каналі
                participant = await client.get_permissions(entity, me)
                
                if participant.is_admin or participant.is_creator:
                    admin_channels.append(entity)
                    status = "👑 CREATOR" if participant.is_creator else "👮 ADMIN"
                    channel_type = "📢 Канал" if getattr(entity, 'broadcast', False) else "👥 Група"
                    username_str = f"@{entity.username}" if entity.username else "Приватний"
                    
                    print(f"  {status} {channel_type}: {entity.title}")
                    print(f"       {username_str} | ID: {entity.id}")
                    print(f"       Учасників: {getattr(entity, 'participants_count', 'N/A')}")
                    
            except Exception as e:
                print(f"  ⚠️ Не вдалося перевірити права для {entity.title}: {e}")
    
    if not admin_channels:
        print("  ❌ Каналів де ви адмін не знайдено")
    
    print()
    print("-" * 50)
    
    # 3. Для кожного каналу отримуємо invite links
    print("🔗 ЗАПРОШУВАЛЬНІ ПОСИЛАННЯ:")
    
    for channel in admin_channels:
        print(f"\n📢 Канал: {channel.title} (ID: {channel.id})")
        
        try:
            # Отримуємо всі invite links створені нашим користувачем
            invites = await client(GetExportedChatInvitesRequest(
                peer=channel,
                admin_id=me,  # Тільки наші посилання
                limit=50
            ))
            
            if invites.invites:
                print(f"  📝 Знайдено {len(invites.invites)} посилань:")
                
                for invite in invites.invites:
                    status = "🟢 Активне" if not invite.revoked else "🔴 Відкликане"
                    title = invite.title if hasattr(invite, 'title') and invite.title else "Без назви"
                    usage = getattr(invite, 'usage', 0)
                    limit = getattr(invite, 'usage_limit', 0)
                    expire = invite.expire_date.strftime('%Y-%m-%d %H:%M') if invite.expire_date else "Без лімітів"
                    
                    print(f"    {status} {title}")
                    print(f"      🔗 {invite.link}")
                    print(f"      👥 Використань: {usage}/{limit if limit else '∞'}")
                    print(f"      ⏰ Дата закінчення: {expire}")
                    print(f"      📅 Створено: {invite.date.strftime('%Y-%m-%d %H:%M')}")
                    print()
            else:
                print("  ❌ Посилань не знайдено")
                
        except Exception as e:
            print(f"  ❌ Помилка отримання посилань: {e}")
    
    print("-" * 50)
    print("✅ Діагностика завершена")
    
    await client.disconnect()

if __name__ == "__main__":
    asyncio.run(diagnose_channels_and_links())