# parse_real_invite_users.py - ПРАВИЛЬНИЙ парсинг користувачів по посиланнях
import asyncio
import sqlite3
from datetime import datetime
from telethon import TelegramClient
from telethon.tl.functions.messages import GetExportedChatInvitesRequest, GetChatInviteImportersRequest
from config import API_ID, API_HASH, PHONE, DATABASE_PATH, CHANNEL_ID

async def parse_invite_users():
    """Парсинг користувачів по запрошувальних посиланнях"""
    
    client = TelegramClient('session', API_ID, API_HASH)
    await client.start(phone=lambda: PHONE)
    
    try:
        me = await client.get_me()
        
        # Отримуємо канал (convert to PeerChannel if needed)
        if isinstance(CHANNEL_ID, str):
            channel = await client.get_entity(CHANNEL_ID)
        else:
            # Fix channel ID format: -2797005982 -> -1002797005982
            fixed_id = int(str(CHANNEL_ID).replace('-100', '-'))
            if not str(fixed_id).startswith('-100'):
                fixed_id = int(f"-100{abs(fixed_id)}")
            
            try:
                channel = await client.get_entity(fixed_id)
            except:
                # Fallback: try original
                channel = await client.get_entity(CHANNEL_ID)
        
        print(f"📊 Парсинг каналу: {channel.title}")
        print(f"🔑 Ваш ID: {me.id}")
        
        # 1. Отримуємо ВСІ запрошувальні посилання
        print("\n🔗 Завантаження посилань...")
        invites_result = await client(GetExportedChatInvitesRequest(
            peer=channel,
            admin_id=me,
            limit=100
        ))
        
        if not invites_result.invites:
            print("❌ Не знайдено жодного посилання")
            return
        
        print(f"✅ Знайдено {len(invites_result.invites)} посилань")
        
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        total_users = 0
        
        # 2. Для КОЖНОГО посилання отримуємо користувачів
        for invite in invites_result.invites:
            print(f"\n📎 Посилання: {invite.title or 'Без назви'}")
            print(f"   URL: {invite.link}")
            
            # Зберігаємо посилання в БД
            cursor.execute('''
                INSERT OR REPLACE INTO invite_links 
                (link, title, usage_count, usage_limit, created_date, is_active, creator_user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                invite.link,
                invite.title or 'Без назви',
                getattr(invite, 'usage', 0),
                getattr(invite, 'usage_limit', 0),
                invite.date.isoformat(),
                not getattr(invite, 'revoked', False),
                me.id
            ))
            
            # Парсимо користувачів по цьому посиланню
            offset = 0
            link_users = 0
            
            while True:
                try:
                    importers = await client(GetChatInviteImportersRequest(
                        peer=channel,
                        link=invite.link,
                        offset_user=None,
                        limit=100
                    ))
                    
                    if not importers.importers:
                        break
                    
                    for importer in importers.importers:
                        user_id = importer.user_id
                        join_date = importer.date.isoformat()
                        
                        # Оновлюємо користувача в БД
                        cursor.execute('''
                            UPDATE users 
                            SET invite_link = ?, join_date = ?
                            WHERE user_id = ?
                        ''', (invite.link, join_date, user_id))
                        
                        if cursor.rowcount > 0:
                            link_users += 1
                            total_users += 1
                    
                    # Якщо отримали менше ніж limit, це останній батч
                    if len(importers.importers) < 100:
                        break
                    
                    offset += len(importers.importers)
                    await asyncio.sleep(1)  # Rate limit
                    
                except Exception as e:
                    print(f"   ⚠️ Помилка парсингу: {e}")
                    break
            
            print(f"   ✅ Знайдено {link_users} користувачів")
            
            # Оновлюємо кількість в БД
            cursor.execute('''
                UPDATE invite_links 
                SET users_in_db = ?
                WHERE link = ?
            ''', (link_users, invite.link))
        
        conn.commit()
        conn.close()
        
        print(f"\n🎉 ЗАВЕРШЕНО!")
        print(f"   Всього оброблено: {total_users} зв'язок user↔link")
        
    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(parse_invite_users())