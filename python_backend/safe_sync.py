# safe_sync.py - Безпечна синхронізація БЕЗ втрати користувачів
import asyncio
import sqlite3
from datetime import datetime
from telethon import TelegramClient
from telethon.tl.functions.messages import GetExportedChatInvitesRequest
from config import API_ID, API_HASH, PHONE, DATABASE_PATH

class SafeSync:
    def __init__(self):
        self.client = TelegramClient('session', API_ID, API_HASH)
        self.my_user_id = None
        
    async def start(self):
        await self.client.start(phone=lambda: PHONE)
        me = await self.client.get_me()
        self.my_user_id = me.id
        print(f"👤 Мій ID: {self.my_user_id}")
        
    async def stop(self):
        await self.client.disconnect()
        
    def ensure_tables_exist(self):
        """Перевірка що таблиці існують (БЕЗ видалення користувачів)"""
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Створюємо таблиці ЯКЩО їх немає (але НЕ видаляємо існуючі)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                username TEXT,
                participants_count INTEGER DEFAULT 0,
                is_private BOOLEAN DEFAULT 1,
                is_admin BOOLEAN DEFAULT 0,
                is_creator BOOLEAN DEFAULT 0,
                sync_date TEXT NOT NULL
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS invite_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                link TEXT UNIQUE NOT NULL,
                title TEXT DEFAULT '',
                channel_id INTEGER NOT NULL,
                usage_count INTEGER DEFAULT 0,
                usage_limit INTEGER DEFAULT 0,
                created_date TEXT NOT NULL,
                expire_date TEXT,
                is_active BOOLEAN DEFAULT 1,
                is_revoked BOOLEAN DEFAULT 0,
                creator_user_id INTEGER,
                creator_name TEXT DEFAULT '',
                creator_username TEXT DEFAULT '',
                sync_date TEXT NOT NULL,
                FOREIGN KEY (channel_id) REFERENCES channels (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT DEFAULT "",
                first_name TEXT DEFAULT "",
                last_name TEXT DEFAULT "",
                phone TEXT DEFAULT "",
                join_date TEXT NOT NULL,
                last_seen TEXT DEFAULT "",
                avatar_path TEXT DEFAULT "",
                is_premium INTEGER DEFAULT 0,
                is_bot INTEGER DEFAULT 0,
                invite_link TEXT DEFAULT "",
                is_admin INTEGER DEFAULT 0,
                channel_id INTEGER DEFAULT NULL,
                FOREIGN KEY (channel_id) REFERENCES channels (id)
            )
        ''')
        
        conn.commit()
        conn.close()
        print("✅ Таблиці перевірені (користувачі ЗБЕРЕЖЕНІ)")
        
    async def sync_channels_safe(self):
        """Безпечна синхронізація каналів"""
        print("\n📢 Синхронізація каналів (безпечна)...")
        
        channels = []
        
        async for dialog in self.client.iter_dialogs():
            entity = dialog.entity
            
            if hasattr(entity, 'megagroup') or hasattr(entity, 'broadcast'):
                try:
                    participant = await self.client.get_permissions(entity, self.my_user_id)
                    
                    if participant.is_admin or participant.is_creator:
                        channel_data = {
                            'id': entity.id,
                            'title': entity.title,
                            'username': entity.username,
                            'participants_count': getattr(entity, 'participants_count', 0),
                            'is_private': entity.username is None,
                            'is_admin': participant.is_admin,
                            'is_creator': participant.is_creator,
                            'sync_date': datetime.now().isoformat()
                        }
                        channels.append(channel_data)
                        print(f"  ✅ {entity.title} (ID: {entity.id})")
                        
                except Exception as e:
                    print(f"  ⚠️ Помилка {entity.title}: {e}")
        
        # ОНОВЛЮЄМО канали (INSERT OR REPLACE)
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        for channel in channels:
            cursor.execute('''
                INSERT OR REPLACE INTO channels 
                (id, title, username, participants_count, is_private, is_admin, is_creator, sync_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                channel['id'], channel['title'], channel['username'],
                channel['participants_count'], channel['is_private'],
                channel['is_admin'], channel['is_creator'], channel['sync_date']
            ))
        
        conn.commit()
        conn.close()
        
        print(f"✅ Оновлено {len(channels)} каналів")
        return channels
        
    async def sync_invite_links_safe(self):
        """Безпечна синхронізація invite links"""
        print("\n🔗 Синхронізація invite links (зберігаючи користувачів)...")
        
        me = await self.client.get_me()
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Отримуємо канали
        cursor.execute('SELECT id, title FROM channels WHERE is_admin = 1 OR is_creator = 1')
        channels = cursor.fetchall()
        
        total_links = 0
        new_links = 0
        
        for channel_id, channel_title in channels:
            try:
                entity = await self.client.get_entity(int(channel_id))
                print(f"\n  📢 {channel_title}:")
                
                # Отримуємо МОЇ посилання
                invites = await self.client(GetExportedChatInvitesRequest(
                    peer=entity,
                    admin_id=me,
                    limit=50
                ))
                
                channel_links = 0
                channel_new = 0
                
                for invite in invites.invites:
                    title = getattr(invite, 'title', '') or 'Без назви'
                    
                    # Перевіряємо чи посилання вже є в БД
                    cursor.execute('SELECT id FROM invite_links WHERE link = ?', (invite.link,))
                    exists = cursor.fetchone()
                    
                    link_data = {
                        'link': invite.link,
                        'title': title,
                        'channel_id': channel_id,
                        'usage_count': getattr(invite, 'usage', 0) or 0,
                        'usage_limit': getattr(invite, 'usage_limit', 0) or 0,
                        'created_date': invite.date.isoformat(),
                        'expire_date': invite.expire_date.isoformat() if invite.expire_date else None,
                        'is_active': not getattr(invite, 'revoked', False),
                        'is_revoked': getattr(invite, 'revoked', False),
                        'creator_user_id': me.id,
                        'creator_name': f"{me.first_name or ''} {me.last_name or ''}".strip(),
                        'creator_username': me.username or '',
                        'sync_date': datetime.now().isoformat()
                    }
                    
                    if exists:
                        # ОНОВЛЮЄМО існуюче (зберігаючи зв'язки з користувачами)
                        cursor.execute('''
                            UPDATE invite_links 
                            SET title = ?, usage_count = ?, is_active = ?, sync_date = ?
                            WHERE link = ?
                        ''', (
                            link_data['title'], link_data['usage_count'], 
                            link_data['is_active'], link_data['sync_date'], 
                            link_data['link']
                        ))
                        print(f"    🔄 Оновлено: {title}")
                    else:
                        # ДОДАЄМО нове
                        cursor.execute('''
                            INSERT INTO invite_links 
                            (link, title, channel_id, usage_count, usage_limit, created_date, expire_date,
                             is_active, is_revoked, creator_user_id, creator_name, creator_username, sync_date)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            link_data['link'], link_data['title'], link_data['channel_id'],
                            link_data['usage_count'], link_data['usage_limit'], 
                            link_data['created_date'], link_data['expire_date'],
                            link_data['is_active'], link_data['is_revoked'],
                            link_data['creator_user_id'], link_data['creator_name'],
                            link_data['creator_username'], link_data['sync_date']
                        ))
                        print(f"    ✅ НОВЕ: {title}")
                        channel_new += 1
                        new_links += 1
                    
                    print(f"       🔗 {invite.link[:40]}...")
                    print(f"       📅 {invite.date.strftime('%Y-%m-%d %H:%M')} | 👥 {link_data['usage_count']} використань")
                    
                    channel_links += 1
                
                print(f"    📊 {channel_title}: {channel_links} посилань ({channel_new} нових)")
                total_links += channel_links
                
            except Exception as e:
                print(f"    ❌ Помилка {channel_title}: {e}")
        
        conn.commit()
        conn.close()
        
        print(f"\n✅ ПІДСУМОК: {total_links} посилань ({new_links} нових)")
        return total_links, new_links
        
    async def safe_full_sync(self):
        """Повна безпечна синхронізація"""
        print("🚀 Початок БЕЗПЕЧНОЇ синхронізації...")
        print("👥 Користувачі БУДУТЬ ЗБЕРЕЖЕНІ!")
        
        self.ensure_tables_exist()
        await self.start()
        
        try:
            # Підрахуємо користувачів ДО синхронізації
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM users')
            users_before = cursor.fetchone()[0]
            conn.close()
            print(f"👥 Користувачів ДО: {users_before}")
            
            channels = await self.sync_channels_safe()
            total_links, new_links = await self.sync_invite_links_safe()
            
            # Підрахуємо користувачів ПІСЛЯ синхронізації
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM users')
            users_after = cursor.fetchone()[0]
            conn.close()
            
            print(f"\n" + "="*50)
            print(f"✅ БЕЗПЕЧНА СИНХРОНІЗАЦІЯ ЗАВЕРШЕНА!")
            print(f"📢 Каналів: {len(channels)}")
            print(f"🔗 Посилань: {total_links} ({new_links} нових)")
            print(f"👥 Користувачів: {users_after} (збережено {users_before})")
            print(f"👤 Всі посилання від ID: {self.my_user_id}")
            
            if new_links > 0:
                print(f"\n🎉 ЗНАЙДЕНО {new_links} НОВИХ ПОСИЛАНЬ!")
            else:
                print(f"\n💡 Нових посилань немає")
            
        except Exception as e:
            print(f"❌ Помилка: {e}")
            
        finally:
            await self.stop()

async def main():
    sync = SafeSync()
    await sync.safe_full_sync()

if __name__ == "__main__":
    asyncio.run(main())