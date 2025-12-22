# parse_invite_users.py - Парсинг користувачів конкретних invite links
import asyncio
import sqlite3
from telethon.tl.functions.messages import GetChatInviteImportersRequest
from telethon.tl.types import InputUserEmpty
from telethon.tl.types import InputChannel
from datetime import datetime
from telegram_userbot import TelegramUserbot
from database_migration import migrate_database
from config import *

async def parse_invite_link_users():
    """Парсинг користувачів для кожного invite link окремо"""
    print("🔗 Парсинг користувачів по invite links...")
    
    migrate_database()
    
    userbot = TelegramUserbot()
    
    try:
        # Підключення
        await userbot.client.start(phone=lambda: PHONE)
        channel_identifier = CHANNEL_ID if not CHANNEL_USERNAME else CHANNEL_USERNAME
        userbot.channel_entity = await userbot.client.get_entity(channel_identifier)
        
        channel_name = getattr(userbot.channel_entity, 'title', 'Невідомий канал')
        print(f"✅ Підключено до каналу: {channel_name}")
        
        # Отримуємо всі invite links з бази
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute('SELECT link, title FROM invite_links WHERE is_active = 1')
        invite_links = cursor.fetchall()
        
        if not invite_links:
            print("❌ Не знайдено активних invite links")
            return
        
        print(f"📋 Знайдено {len(invite_links)} invite links для парсингу")
        
        total_assigned = 0
        
        for link, title in invite_links:
            print(f"\n🔗 Парсинг посилання: {title}")
            print(f"   Link: {link}")
            
            try:
                # Витягуємо hash з посилання (після t.me/+)
                if '/+' in link:
                    invite_hash = link.split('/+')[1]
                elif '?start=' in link:
                    invite_hash = link.split('?start=')[1]
                else:
                    print(f"   ❌ Невідомий формат посилання: {link}")
                    continue
                
                print(f"   Hash: {invite_hash}")
                
                # Отримуємо користувачів які приєдналися через це посилання
                result = await userbot.client(GetChatInviteImportersRequest(
                    peer=InputChannel(
                        channel_id=userbot.channel_entity.id,
                        access_hash=userbot.channel_entity.access_hash
                    ),
                    link=invite_hash,
                    limit=100,
                    offset_date=0,                # ← не забудьте виправити з None
                    offset_user=InputUserEmpty()  # ← і це теж
                ))
                
                users_found = len(result.importers)
                print(f"   👥 Знайдено {users_found} користувачів")
                
                if users_found == 0:
                    print(f"   ⚠️ Користувачі не знайдені для цього посилання")
                    continue
                
                # Обробляємо кожного користувача
                assigned_count = 0
                for importer in result.importers:
                    user_id = importer.user_id
                    join_date = importer.date.isoformat()
                    
                    # Оновлюємо invite_link для цього користувача
                    cursor.execute('''
                        UPDATE users 
                        SET invite_link = ?, join_date = ?
                        WHERE user_id = ?
                    ''', (link, join_date, user_id))
                    
                    if cursor.rowcount > 0:
                        assigned_count += 1
                        
                        # Отримуємо ім'я користувача для логування
                        cursor.execute('SELECT first_name, last_name FROM users WHERE user_id = ?', (user_id,))
                        user_data = cursor.fetchone()
                        if user_data:
                            name = f"{user_data[0]} {user_data[1]}".strip()
                            print(f"     ✅ {name} (ID: {user_id})")
                
                total_assigned += assigned_count
                print(f"   📊 Призначено: {assigned_count} користувачів")
                
                # Оновлюємо usage_count в invite_links
                cursor.execute('''
                    UPDATE invite_links 
                    SET usage_count = ?
                    WHERE link = ?
                ''', (users_found, link))
                
            except Exception as e:
                print(f"   ❌ Помилка парсингу посилання {title}: {e}")
                continue
        
        conn.commit()
        
        print(f"\n✅ Парсинг завершено!")
        print(f"📊 Загалом призначено: {total_assigned} користувачів")
        
        # Показуємо фінальну статистику
        print(f"\n📈 Статистика по посиланнях:")
        cursor.execute('''
            SELECT il.title, il.link, COUNT(u.user_id) as users_count
            FROM invite_links il
            LEFT JOIN users u ON il.link = u.invite_link
            GROUP BY il.link, il.title
            ORDER BY users_count DESC
        ''')
        
        results = cursor.fetchall()
        for title, link, users_count in results:
            print(f"   🔗 {title}: {users_count} користувачів")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Загальна помилка: {e}")
    finally:
        await userbot.client.disconnect()

async def main():
    await parse_invite_link_users()

if __name__ == "__main__":
    asyncio.run(main())