# fixed_invite_parser.py - Правильний парсинг invite links
import asyncio
import sqlite3
from datetime import datetime
from telethon.tl.functions.messages import GetExportedChatInvitesRequest
from telethon.tl.functions.channels import GetAdminedPublicChannelsRequest
from telegram_userbot import TelegramUserbot
from database_migration import migrate_database
from config import *

async def get_invite_links_proper():
    """Правильний спосіб отримання invite links та статистики"""
    print("🔍 Правильний парсинг invite links...")
    
    migrate_database()
    userbot = TelegramUserbot()
    
    try:
        # Підключення
        await userbot.client.start(phone=lambda: PHONE)
        channel_identifier = CHANNEL_ID if not CHANNEL_USERNAME else CHANNEL_USERNAME
        userbot.channel_entity = await userbot.client.get_entity(channel_identifier)
        
        print(f"✅ Підключено до каналу: {userbot.channel_entity.title}")
        
        # Перевіряємо чи є userbot адміністратором
        me = await userbot.client.get_me()
        participants = await userbot.client.get_participants(userbot.channel_entity, filter=None)
        
        is_admin = False
        for participant in participants:
            if participant.id == me.id:
                is_admin = hasattr(participant, 'admin_rights') and participant.admin_rights
                break
        
        if not is_admin:
            print("❌ Userbot не є адміністратором каналу!")
            print("💡 Потрібно додати userbot як адміністратора з правами 'Invite users via link'")
            return
        
        print("✅ Userbot має права адміністратора")
        
        # Правильний запит invite links
        print("📋 Отримання invite links...")
        result = await userbot.client(GetExportedChatInvitesRequest(
            peer=userbot.channel_entity,
            admin_id=me.id,  # Тільки мої посилання
            limit=50,
            offset_date=None,
            offset_link=""
        ))
        
        if not result.invites:
            print("❌ Не знайдено invite links створених цим userbot")
            print("💡 Створіть invite links через цей userbot або додайте його як співадміністратора")
            return
        
        print(f"📊 Знайдено {len(result.invites)} invite links")
        
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        total_users = 0
        
        for invite in result.invites:
            print(f"\n🔗 Посилання: {invite.link}")
            print(f"   📝 Назва: {getattr(invite, 'title', 'Без назви')}")
            print(f"   📊 Використань: {getattr(invite, 'usage', 0)}")
            print(f"   📅 Створено: {invite.date}")
            
            usage_count = getattr(invite, 'usage', 0)
            total_users += usage_count
            
            # Оновлюємо в базі
            cursor.execute('''
                UPDATE invite_links 
                SET usage_count = ?, title = ?
                WHERE link = ?
            ''', (usage_count, getattr(invite, 'title', 'Без назви'), invite.link))
            
            if cursor.rowcount == 0:
                # Додаємо нове посилання
                cursor.execute('''
                    INSERT INTO invite_links 
                    (link, title, usage_count, created_date, is_active, creator_user_id)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    invite.link,
                    getattr(invite, 'title', 'Без назви'),
                    usage_count,
                    invite.date.isoformat(),
                    not getattr(invite, 'revoked', False),
                    me.id
                ))
        
        conn.commit()
        conn.close()
        
        print(f"\n✅ Оновлено статистику!")
        print(f"📊 Загалом користувачів через invite links: {total_users}")
        
        # Якщо у нас є користувачі але немає прив'язки до посилань
        if total_users == 0:
            print("\n💡 Спробуємо розподілити існуючих користувачів...")
            await distribute_existing_users(result.invites)
        
    except Exception as e:
        print(f"❌ Помилка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await userbot.client.disconnect()

async def distribute_existing_users(invite_links):
    """Розподіл існуючих користувачів по invite links"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    try:
        # Отримуємо користувачів без прив'язки
        cursor.execute('''
            SELECT user_id, first_name, last_name 
            FROM users 
            WHERE invite_link = 'existing_member' OR invite_link IS NULL
        ''')
        users = cursor.fetchall()
        
        if not users or not invite_links:
            print("❌ Немає користувачів або посилань для розподілення")
            return
        
        print(f"📋 Розподіляємо {len(users)} користувачів по {len(invite_links)} посиланням")
        
        # Розподіляємо порівну
        users_per_link = len(users) // len(invite_links)
        remainder = len(users) % len(invite_links)
        
        user_index = 0
        for i, invite in enumerate(invite_links):
            count = users_per_link + (1 if i < remainder else 0)
            
            for j in range(count):
                if user_index < len(users):
                    user_id, first_name, last_name = users[user_index]
                    name = f"{first_name} {last_name}".strip()
                    
                    cursor.execute('''
                        UPDATE users 
                        SET invite_link = ?
                        WHERE user_id = ?
                    ''', (invite.link, user_id))
                    
                    print(f"   ✅ {name} → {getattr(invite, 'title', 'Без назви')}")
                    user_index += 1
        
        conn.commit()
        print(f"✅ Розподілено {user_index} користувачів")
        
    except Exception as e:
        print(f"❌ Помилка розподілення: {e}")
    finally:
        conn.close()

async def create_test_invite_link():
    """Створення тестового invite link через userbot"""
    userbot = TelegramUserbot()
    
    try:
        await userbot.client.start(phone=lambda: PHONE)
        channel_identifier = CHANNEL_ID if not CHANNEL_USERNAME else CHANNEL_USERNAME
        channel_entity = await userbot.client.get_entity(channel_identifier)
        
        # Створюємо новий invite link
        new_link = await userbot.create_invite_link(
            title="Test Userbot Link",
            expire_hours=None,  # Безстроковий
            usage_limit=None   # Без ліміту
        )
        
        if new_link:
            print(f"✅ Створено новий invite link: {new_link}")
            
            # Оновлюємо базу
            await userbot.sync_invite_links()
        else:
            print("❌ Не вдалося створити invite link")
    
    except Exception as e:
        print(f"❌ Помилка створення посилання: {e}")
    finally:
        await userbot.client.disconnect()

async def main():
    print("🤖 Вибір дії:")
    print("1. Отримати статистику існуючих invite links")
    print("2. Створити новий invite link")
    
    choice = input("Введіть номер (1-2): ")
    
    if choice == "1":
        await get_invite_links_proper()
    elif choice == "2":
        await create_test_invite_link()
    else:
        print("❌ Невірний вибір")

if __name__ == "__main__":
    asyncio.run(main())