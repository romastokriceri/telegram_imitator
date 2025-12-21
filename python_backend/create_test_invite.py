# create_test_invite.py - Створення тестових invite links
import asyncio
import sqlite3
from datetime import datetime, timedelta
from telethon import TelegramClient
from telethon.tl.functions.messages import ExportChatInviteRequest
from config import *

async def create_test_invite_link():
    """Створення тестового запрошувального посилання"""
    print("🔗 Створення тестового invite link...")
    
    client = TelegramClient('create_invite', API_ID, API_HASH)
    
    try:
        await client.start(phone=lambda: PHONE)
        me = await client.get_me()
        
        # Отримуємо канал
        channel_identifier = CHANNEL_ID if not CHANNEL_USERNAME else CHANNEL_USERNAME
        channel_entity = await client.get_entity(channel_identifier)
        
        print(f"👤 Userbot: {me.first_name} (@{me.username or 'no_username'})")
        print(f"📺 Канал: {channel_entity.title}")
        print("-" * 50)
        
        # Меню вибору типу посилання
        print("Виберіть тип invite link:")
        print("1. 🔄 Безстроковий без лімітів")
        print("2. ⏰ З терміном дії (24 години)")
        print("3. 🔢 З лімітом використань (10 разів)")
        print("4. 🎯 З терміном та лімітом")
        print("5. 📝 Користувацький")
        
        choice = input("\nВведіть номер (1-5): ").strip()
        
        # Параметри за замовчуванням
        title = f"Test Link {datetime.now().strftime('%H:%M')}"
        expire_date = None
        usage_limit = None
        
        if choice == "1":
            title = "Безстроковий тест"
            
        elif choice == "2":
            title = "24-годинний тест"
            expire_date = datetime.now() + timedelta(hours=24)
            
        elif choice == "3":
            title = "Ліміт 10 використань"
            usage_limit = 10
            
        elif choice == "4":
            title = "1 година + 5 використань"
            expire_date = datetime.now() + timedelta(hours=1)
            usage_limit = 5
            
        elif choice == "5":
            title = input("Введіть назву посилання: ").strip() or title
            
            exp_choice = input("Термін дії? (y/N): ").strip().lower()
            if exp_choice == 'y':
                hours = int(input("Скільки годин? ") or "24")
                expire_date = datetime.now() + timedelta(hours=hours)
            
            limit_choice = input("Ліміт використань? (y/N): ").strip().lower()
            if limit_choice == 'y':
                usage_limit = int(input("Скільки використань? ") or "10")
        else:
            print("❌ Неправильний вибір, використовую дефолтні параметри")
        
        print(f"\n🔗 Створення invite link...")
        print(f"   📝 Назва: {title}")
        print(f"   ⏰ Термін: {expire_date.strftime('%Y-%m-%d %H:%M') if expire_date else 'Безстроковий'}")
        print(f"   🔢 Ліміт: {usage_limit or 'Без ліміту'}")
        
        # Створення invite link
        result = await client(ExportChatInviteRequest(
            peer=channel_entity,
            title=title,
            expire_date=expire_date,
            usage_limit=usage_limit,
            request_needed=False  # Автоматичне підтвердження
        ))
        
        invite_link = result.link
        print(f"\n✅ Invite link створено!")
        print(f"🔗 Посилання: {invite_link}")
        
        # Збереження в базу даних
        await save_invite_to_database(invite_link, title, expire_date, usage_limit, me.id)
        
        # Показуємо QR код (опціонально)
        show_qr = input("\nПоказати QR код? (y/N): ").strip().lower()
        if show_qr == 'y':
            generate_qr_code(invite_link)
        
        # Тестування посилання
        test_link = input("Протестувати посилання? (y/N): ").strip().lower()
        if test_link == 'y':
            await test_invite_link(client, channel_entity, invite_link)
        
        return invite_link
        
    except Exception as e:
        print(f"❌ Помилка створення invite link: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        await client.disconnect()

async def save_invite_to_database(invite_link, title, expire_date, usage_limit, creator_id):
    """Збереження invite link в базу даних"""
    try:
        # Ініціалізація бази якщо потрібно
        try:
            from database_migration import migrate_database
            migrate_database()
        except ImportError:
            pass
        
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Перевіряємо чи посилання вже існує
        cursor.execute('SELECT id FROM invite_links WHERE link = ?', (invite_link,))
        exists = cursor.fetchone()
        
        if not exists:
            cursor.execute('''
                INSERT INTO invite_links 
                (link, title, expire_date, usage_limit, usage_count, created_date, is_active, creator_user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                invite_link,
                title,
                expire_date.isoformat() if expire_date else None,
                usage_limit or 0,
                0,  # usage_count
                datetime.now().isoformat(),
                True,  # is_active
                creator_id
            ))
            
            conn.commit()
            print(f"💾 Invite link збережено в базу даних")
        else:
            print(f"⚠️ Invite link вже існує в базі даних")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Помилка збереження в БД: {e}")

def generate_qr_code(invite_link):
    """Генерація QR коду для invite link"""
    try:
        import qrcode
        from PIL import Image
        
        # Створення QR коду
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(invite_link)
        qr.make(fit=True)
        
        # Створення зображення
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Збереження QR коду
        qr_filename = f"invite_qr_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        img.save(qr_filename)
        
        print(f"📱 QR код збережено: {qr_filename}")
        print(f"   Можна відсканувати телефоном для швидкого переходу")
        
    except ImportError:
        print("📱 Для QR кодів встановіть: pip install qrcode[pil]")
    except Exception as e:
        print(f"❌ Помилка створення QR коду: {e}")

async def test_invite_link(client, channel_entity, invite_link):
    """Тестування створеного invite link"""
    print(f"\n🧪 Тестування invite link...")
    
    try:
        from telethon.tl.functions.messages import GetExportedChatInvitesRequest
        
        # Отримуємо інформацію про всі invite links
        result = await client(GetExportedChatInvitesRequest(
            peer=channel_entity,
            admin_id=None,
            limit=50,
            offset_date=None,
            offset_link=""
        ))
        
        # Шукаємо наш invite link
        for invite in result.invites:
            if invite.link == invite_link:
                print(f"✅ Invite link знайдено в списку каналу!")
                print(f"   📝 Назва: {getattr(invite, 'title', 'Без назви')}")
                print(f"   📊 Використань: {getattr(invite, 'usage', 0)}")
                print(f"   🔢 Ліміт: {getattr(invite, 'usage_limit', 'Без ліміту')}")
                print(f"   ⏰ Створено: {invite.date}")
                print(f"   🔄 Активний: {'✅' if not getattr(invite, 'revoked', False) else '❌'}")
                return True
        
        print(f"❌ Invite link не знайдено в списку каналу")
        return False
        
    except Exception as e:
        print(f"❌ Помилка тестування: {e}")
        return False

async def create_multiple_test_links():
    """Створення кількох тестових посилань одразу"""
    print("🔗 Створення кількох тестових invite links...")
    
    client = TelegramClient('create_multiple', API_ID, API_HASH)
    
    try:
        await client.start(phone=lambda: PHONE)
        
        # Отримуємо канал
        channel_identifier = CHANNEL_ID if not CHANNEL_USERNAME else CHANNEL_USERNAME
        channel_entity = await client.get_entity(channel_identifier)
        me = await client.get_me()
        
        print(f"📺 Канал: {channel_entity.title}")
        
        # Шаблони посилань
        link_templates = [
            {
                'title': 'Flutter Test Link',
                'expire_hours': None,
                'usage_limit': None
            },
            {
                'title': 'Marketing Campaign',
                'expire_hours': 72,
                'usage_limit': 50
            },
            {
                'title': 'VIP Access',
                'expire_hours': None,
                'usage_limit': 10
            },
            {
                'title': 'Limited Time Offer',
                'expire_hours': 24,
                'usage_limit': 100
            },
            {
                'title': 'Friends & Family',
                'expire_hours': 168,  # 1 тиждень
                'usage_limit': None
            }
        ]
        
        created_links = []
        
        for i, template in enumerate(link_templates, 1):
            print(f"\n{i}. Створення: {template['title']}")
            
            expire_date = None
            if template['expire_hours']:
                expire_date = datetime.now() + timedelta(hours=template['expire_hours'])
            
            try:
                result = await client(ExportChatInviteRequest(
                    peer=channel_entity,
                    title=template['title'],
                    expire_date=expire_date,
                    usage_limit=template['usage_limit'],
                    request_needed=False
                ))
                
                invite_link = result.link
                created_links.append({
                    'link': invite_link,
                    'title': template['title']
                })
                
                # Збереження в БД
                await save_invite_to_database(
                    invite_link, 
                    template['title'], 
                    expire_date, 
                    template['usage_limit'], 
                    me.id
                )
                
                print(f"   ✅ {invite_link}")
                
                # Затримка між створенням
                await asyncio.sleep(1)
                
            except Exception as e:
                print(f"   ❌ Помилка: {e}")
        
        print(f"\n📊 Створено {len(created_links)} invite links:")
        for link_info in created_links:
            print(f"   🔗 {link_info['title']}: {link_info['link']}")
        
        return created_links
        
    except Exception as e:
        print(f"❌ Помилка: {e}")
        return []
    finally:
        await client.disconnect()

async def main():
    """Головне меню"""
    print("🔗 Створення тестових invite links")
    print("=" * 50)
    print("1. Створити одне тестове посилання")
    print("2. Створити кілька тестових посилань")
    print("3. Показати існуючі посилання")
    
    choice = input("\nВведіть номер (1-3): ").strip()
    
    if choice == "1":
        link = await create_test_invite_link()
        if link:
            print(f"\n🎉 Готово! Invite link: {link}")
    elif choice == "2":
        links = await create_multiple_test_links()
        print(f"\n🎉 Створено {len(links)} invite links")
    elif choice == "3":
        await show_existing_links()
    else:
        print("❌ Неправильний вибір")

async def show_existing_links():
    """Показати існуючі invite links з бази"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT link, title, created_date, usage_count, usage_limit, is_active
            FROM invite_links 
            ORDER BY created_date DESC
        ''')
        
        links = cursor.fetchall()
        conn.close()
        
        if links:
            print(f"\n📋 Існуючі invite links ({len(links)}):")
            for i, (link, title, created, usage, limit, active) in enumerate(links, 1):
                status = "🟢 Активний" if active else "🔴 Неактивний"
                print(f"\n{i}. {title}")
                print(f"   {status}")
                print(f"   🔗 {link}")
                print(f"   📊 Використань: {usage}/{limit or '∞'}")
                print(f"   📅 Створено: {created}")
        else:
            print("❌ Invite links не знайдено в базі")
            
    except Exception as e:
        print(f"❌ Помилка читання бази: {e}")

if __name__ == "__main__":
    asyncio.run(main())