# test_collection.py - Тест збору користувачів
import asyncio
from telethon import TelegramClient
from config import *

async def test_collection():
    """Тестуємо чи можемо зібрати користувачів"""
    client = TelegramClient('test_session', API_ID, API_HASH)
    
    try:
        print("🔐 Авторизація...")
        await client.start(phone=PHONE)
        print("✅ Авторизація успішна")
        
        print(f"\n📡 Пробуємо отримати канал з ID: {CHANNEL_ID}")
        
        try:
            # Пробуємо по ID
            channel = await client.get_entity(CHANNEL_ID)
            print(f"✅ Канал знайдено: {channel.title}")
            print(f"   Тип: {type(channel).__name__}")
            print(f"   ID: {channel.id}")
            print(f"   Username: {getattr(channel, 'username', 'немає')}")
            print(f"   Учасників: {getattr(channel, 'participants_count', 'невідомо')}")
            
            # Перевіряємо права
            try:
                me = await client.get_me()
                permissions = await client.get_permissions(channel, me)
                print(f"\n👤 Ваші права в каналі:")
                print(f"   Адмін: {permissions.is_admin}")
                print(f"   Власник: {permissions.is_creator}")
                print(f"   Можете переглядати учасників: {permissions.view_messages}")
            except:
                print("   ⚠️ Не вдалось отримати права")
            
            # Пробуємо отримати учасників
            print(f"\n👥 Пробуємо отримати учасників...")
            count = 0
            users_sample = []
            
            try:
                async for user in client.iter_participants(channel, limit=10):
                    count += 1
                    users_sample.append({
                        'id': user.id,
                        'name': f"{user.first_name or ''} {user.last_name or ''}".strip(),
                        'username': user.username or 'немає'
                    })
                
                if count > 0:
                    print(f"✅ Можемо отримати учасників! Приклад перших {count}:")
                    for u in users_sample[:5]:
                        print(f"   • {u['name']} (@{u['username']}) ID:{u['id']}")
                    
                    # Рахуємо всіх
                    print("\n📊 Рахуємо всіх учасників (може зайняти час)...")
                    total = 0
                    async for _ in client.iter_participants(channel, limit=None):
                        total += 1
                        if total % 100 == 0:
                            print(f"   Пораховано: {total}")
                    
                    print(f"\n✅ ВСЬОГО УЧАСНИКІВ: {total}")
                    print("   Збір користувачів працюватиме!")
                    
                else:
                    print("❌ Не вдалось отримати учасників")
                    print("   Можливі причини:")
                    print("   1. Це приватний канал і у вас немає прав")
                    print("   2. Це публічний канал (бот не може бачити підписників)")
                    print("   3. Неправильний CHANNEL_ID")
                    
            except Exception as e:
                print(f"❌ Помилка отримання учасників: {e}")
                print("\n💡 Рішення:")
                print("   1. Для публічного каналу - конвертуйте в супергрупу")
                print("   2. Для приватного - переконайтесь що маєте права адміна")
                print("   3. Використовуйте правильний CHANNEL_ID")
                
        except Exception as e:
            print(f"❌ Помилка отримання каналу: {e}")
            print("\n💡 Спробуємо знайти ваші канали...")
            
            print("\n📋 Ваші канали де ви адмін:")
            admin_channels = []
            async for dialog in client.iter_dialogs():
                if dialog.is_channel:
                    try:
                        permissions = await client.get_permissions(dialog.entity, 'me')
                        if permissions.is_admin or permissions.is_creator:
                            admin_channels.append({
                                'id': dialog.entity.id,
                                'title': dialog.entity.title,
                                'username': getattr(dialog.entity, 'username', '')
                            })
                    except:
                        continue
            
            if admin_channels:
                for ch in admin_channels[:10]:
                    print(f"   • {ch['title']}")
                    print(f"     ID: {ch['id']}")
                    print(f"     Username: @{ch['username']}" if ch['username'] else "     Приватний")
                    print()
                
                print(f"\n💡 Скопіюйте потрібний ID і вставте в config.py:")
                print(f"   CHANNEL_ID = -100XXXXXXXXXX")
            else:
                print("   Не знайдено каналів де ви адмін")
                
    except Exception as e:
        print(f"❌ Критична помилка: {e}")
    
    finally:
        await client.disconnect()
        print("\n🔚 Тест завершено")

if __name__ == "__main__":
    print("🧪 ТЕСТ ЗБОРУ КОРИСТУВАЧІВ")
    print("="*60)
    asyncio.run(test_collection())