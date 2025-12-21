# find_private_channel.py - Пошук ID приватного каналу після додавання в адміни
import asyncio
from telethon import TelegramClient
from telethon.tl.functions.channels import GetParticipantRequest
from telethon.tl.types import ChannelParticipantAdmin, ChannelParticipantCreator
from config import *

async def find_private_channel_id():
    """Знаходження ID приватного каналу де userbot є адміном"""
    print("🔍 Пошук приватних каналів де userbot є адміністратором...")
    
    client = TelegramClient('find_private', API_ID, API_HASH)
    
    try:
        await client.start(phone=lambda: PHONE)
        me = await client.get_me()
        
        print(f"👤 Userbot: {me.first_name} (@{me.username or 'no_username'})")
        print(f"📱 ID: {me.id}")
        print("=" * 60)
        
        # Отримуємо всі діалоги
        dialogs = await client.get_dialogs()
        
        admin_channels = []
        total_channels = 0
        
        for dialog in dialogs:
            entity = dialog.entity
            
            # Перевіряємо тільки канали та супергрупи
            if hasattr(entity, 'megagroup') or hasattr(entity, 'broadcast'):
                total_channels += 1
                
                # Перевіряємо admin права
                try:
                    participant = await client(GetParticipantRequest(
                        channel=entity,
                        participant=me.id
                    ))
                    
                    is_admin = False
                    admin_type = "member"
                    
                    if isinstance(participant.participant, ChannelParticipantCreator):
                        is_admin = True
                        admin_type = "CREATOR"
                    elif isinstance(participant.participant, ChannelParticipantAdmin):
                        is_admin = True
                        admin_type = "ADMIN"
                    
                    if is_admin:
                        channel_info = {
                            'title': entity.title,
                            'id': entity.id,
                            'username': getattr(entity, 'username', None),
                            'type': 'megagroup' if getattr(entity, 'megagroup', False) else 'channel',
                            'is_private': not getattr(entity, 'username', None),
                            'participants_count': getattr(entity, 'participants_count', 'N/A'),
                            'admin_type': admin_type
                        }
                        
                        admin_channels.append(channel_info)
                        
                        # Виводимо інформацію
                        privacy = "🔒 ПРИВАТНИЙ" if channel_info['is_private'] else "🌐 ПУБЛІЧНИЙ"
                        channel_type = "📱 Супергрупа" if channel_info['type'] == 'megagroup' else "📺 Канал"
                        
                        print(f"{privacy} {channel_type}")
                        print(f"👑 Права: {admin_type}")
                        print(f"📝 Назва: {entity.title}")
                        print(f"🆔 ID: {entity.id}")
                        
                        if channel_info['username']:
                            print(f"🔗 Username: @{channel_info['username']}")
                        else:
                            print(f"🔗 Username: немає (приватний)")
                            
                        print(f"👥 Учасників: {channel_info['participants_count']}")
                        
                        # Показуємо як оновити конфіг
                        if channel_info['is_private']:
                            print(f"⚙️  Для config.py:")
                            print(f"   CHANNEL_ID = {entity.id}")
                            print(f"   CHANNEL_USERNAME = ''  # Залишити порожнім для приватного")
                        else:
                            print(f"⚙️  Для config.py:")
                            print(f"   CHANNEL_USERNAME = '@{channel_info['username']}'")
                            print(f"   # або CHANNEL_ID = {entity.id}")
                        
                        print("-" * 60)
                        
                except Exception as e:
                    # Userbot не є учасником або немає доступу
                    continue
        
        # Підсумок
        print("📊 ПІДСУМОК:")
        print(f"   Всього каналів/груп: {total_channels}")
        print(f"   З admin правами: {len(admin_channels)}")
        
        if admin_channels:
            print(f"\n🎯 РЕКОМЕНДАЦІЇ:")
            
            # Знаходимо приватні канали
            private_channels = [ch for ch in admin_channels if ch['is_private']]
            if private_channels:
                print(f"   Знайдено {len(private_channels)} приватних каналів з admin правами")
                
                # Рекомендуємо найбільший приватний канал
                best_private = max(private_channels, 
                                 key=lambda x: x['participants_count'] if isinstance(x['participants_count'], int) else 0)
                
                print(f"\n   🏆 Рекомендований приватний канал:")
                print(f"      📝 {best_private['title']}")
                print(f"      🆔 ID: {best_private['id']}")
                print(f"      👥 Учасників: {best_private['participants_count']}")
                
                print(f"\n   📝 Оновіть config.py:")
                print(f"      CHANNEL_ID = {best_private['id']}")
                print(f"      CHANNEL_USERNAME = ''")
                
            # Знаходимо публічні канали
            public_channels = [ch for ch in admin_channels if not ch['is_private']]
            if public_channels:
                print(f"\n   📢 Публічні канали ({len(public_channels)}):")
                for ch in public_channels:
                    print(f"      @{ch['username']} (ID: {ch['id']})")
        else:
            print("   ❌ Не знайдено каналів з admin правами")
            print("   💡 Попросіть власника каналу ще раз додати userbot як адміністратора")
            
    except Exception as e:
        print(f"❌ Помилка: {e}")
    finally:
        await client.disconnect()

async def check_specific_channel_access(channel_id):
    """Перевірка доступу до конкретного каналу по ID"""
    print(f"🔍 Перевірка доступу до каналу ID: {channel_id}")
    
    client = TelegramClient('check_specific', API_ID, API_HASH)
    
    try:
        await client.start(phone=lambda: PHONE)
        
        # Спробуємо отримати інформацію про канал
        try:
            entity = await client.get_entity(channel_id)
            print(f"✅ Доступ до каналу є!")
            print(f"📝 Назва: {entity.title}")
            print(f"🆔 ID: {entity.id}")
            print(f"👥 Учасників: {getattr(entity, 'participants_count', 'N/A')}")
            
            # Перевіряємо admin права
            me = await client.get_me()
            try:
                participant = await client(GetParticipantRequest(
                    channel=entity,
                    participant=me.id
                ))
                
                if isinstance(participant.participant, ChannelParticipantCreator):
                    print("👑 Права: CREATOR (повний доступ)")
                    return True
                elif isinstance(participant.participant, ChannelParticipantAdmin):
                    print("👑 Права: ADMIN")
                    rights = participant.participant.admin_rights
                    print(f"🔗 Може створювати invite links: {'✅' if rights.invite_users else '❌'}")
                    return True
                else:
                    print("❌ Немає admin прав в цьому каналі")
                    return False
                    
            except Exception as e:
                print(f"❌ Не можу перевірити права: {e}")
                return False
                
        except Exception as e:
            print(f"❌ Немає доступу до каналу: {e}")
            print("💡 Можливо ID неправильний або userbot не додано в канал")
            return False
            
    except Exception as e:
        print(f"❌ Помилка підключення: {e}")
        return False
    finally:
        await client.disconnect()

async def main():
    """Головне меню"""
    print("🔍 Пошук приватних каналів з admin правами")
    print("=" * 50)
    print("1. Знайти всі канали де userbot є адміном")
    print("2. Перевірити конкретний канал по ID")
    print("3. Показати поточну конфігурацію")
    
    choice = input("\nВведіть номер (1-3): ").strip()
    
    if choice == "1":
        await find_private_channel_id()
    elif choice == "2":
        channel_id = input("Введіть ID каналу (наприклад: -1001234567890): ").strip()
        try:
            channel_id = int(channel_id)
            await check_specific_channel_access(channel_id)
        except ValueError:
            print("❌ Неправильний формат ID каналу")
    elif choice == "3":
        print(f"\n⚙️  Поточна конфігурація:")
        print(f"   CHANNEL_ID = {CHANNEL_ID}")
        print(f"   CHANNEL_USERNAME = '{CHANNEL_USERNAME}'")
        
        if CHANNEL_USERNAME:
            print(f"   📌 Використовується публічний канал: @{CHANNEL_USERNAME}")
        elif CHANNEL_ID:
            print(f"   📌 Використовується приватний канал ID: {CHANNEL_ID}")
        else:
            print(f"   ❌ Конфігурація не налаштована")
    else:
        print("❌ Неправильний вибір")

if __name__ == "__main__":
    asyncio.run(main())