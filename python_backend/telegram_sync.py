# telegram_sync.py - Безпечна автосинхронізація каналів та посилань
import asyncio
import sqlite3
from datetime import datetime
from telethon import TelegramClient
from telethon.tl.functions.messages import GetExportedChatInvitesRequest
from config import API_ID, API_HASH, PHONE, BOT_TOKEN, DATABASE_PATH

class TelegramSync:
    def __init__(self):
        self.client = TelegramClient('session', API_ID, API_HASH)
        
    async def start(self):
        """Запуск клієнта"""
        if BOT_TOKEN:
            await self.client.start(bot_token=BOT_TOKEN)
        else:
            await self.client.start(phone=lambda: PHONE)
        
    async def stop(self):
        """Зупинка клієнта"""
        await self.client.disconnect()
        
    def init_database(self):
        """Ініціалізація таблиць БД"""
        # Ensure compatibility with existing database
        try:
            from database_migration import migrate_database
            migrate_database()
            print("Database migration completed")
        except ImportError:
            print("No migration found, creating basic tables")
            self._create_basic_tables()
    
    def _create_basic_tables(self):
        """Створення базових таблиць якщо міграція недоступна"""
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Таблиця користувачів (базова)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT '',
                last_name TEXT DEFAULT '',
                phone TEXT DEFAULT '',
                join_date TEXT NOT NULL,
                last_seen TEXT DEFAULT '',
                avatar_path TEXT DEFAULT '',
                is_premium INTEGER DEFAULT 0,
                is_bot INTEGER DEFAULT 0,
                invite_link TEXT DEFAULT '',
                is_admin INTEGER DEFAULT 0
            )
        ''')
        
        # Таблиця invite links (основна для проєкту)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS invite_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                link TEXT UNIQUE NOT NULL,
                title TEXT DEFAULT '',
                usage_count INTEGER DEFAULT 0,
                usage_limit INTEGER DEFAULT 0,
                created_date TEXT NOT NULL,
                expire_date TEXT,
                is_active INTEGER DEFAULT 1,
                creator_user_id INTEGER,
                users_in_db INTEGER DEFAULT 0
            )
        ''')
        
        conn.commit()
        conn.close()

    async def sync_admin_channels(self):
        """Синхронізація каналів де користувач адмін"""
        print("Синхронізація каналів...")
        
        me = await self.client.get_me()
        admin_channels = []
        
        # Шукаємо серед всіх діалогів
        async for dialog in self.client.iter_dialogs():
            entity = dialog.entity
            
            if hasattr(entity, 'megagroup') or hasattr(entity, 'broadcast'):
                try:
                    participant = await self.client.get_permissions(entity, me)
                    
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
                        admin_channels.append(channel_data)
                        
                except Exception as e:
                    print(f"Помилка перевірки {entity.title}: {e}")
        
        # Безпечне збереження каналів в БД
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Створюємо таблицю каналів якщо не існує (ВИПРАВЛЕНА ВЕРСІЯ)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                username TEXT,
                participants_count INTEGER DEFAULT 0,
                is_private INTEGER DEFAULT 1,
                is_admin INTEGER DEFAULT 0,
                is_creator INTEGER DEFAULT 0,
                sync_date TEXT NOT NULL
            )
        ''')
        
        updated_count = 0
        new_count = 0
        
        for channel in admin_channels:
            # Перевіряємо чи існує канал
            cursor.execute('SELECT COUNT(*) FROM channels WHERE id = ?', (channel['id'],))
            exists = cursor.fetchone()[0] > 0
            
            if exists:
                # Оновлюємо існуючий
                cursor.execute('''
                    UPDATE channels SET 
                        title = ?, username = ?, participants_count = ?, 
                        is_admin = ?, is_creator = ?, sync_date = ?
                    WHERE id = ?
                ''', (
                    channel['title'], channel['username'], channel['participants_count'],
                    channel['is_admin'], channel['is_creator'], channel['sync_date'], channel['id']
                ))
                updated_count += 1
                print(f"  Оновлено: {channel['title']}")
            else:
                # Додаємо новий канал
                cursor.execute('''
                    INSERT INTO channels 
                    (id, title, username, participants_count, is_private, is_admin, is_creator, sync_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    channel['id'], channel['title'], channel['username'],
                    channel['participants_count'], channel['is_private'],
                    channel['is_admin'], channel['is_creator'], channel['sync_date']
                ))
                new_count += 1
                print(f"  Додано: {channel['title']}")
        
        conn.commit()
        conn.close()
        
        print(f"Каналів оновлено: {updated_count}, нових: {new_count}")
        return admin_channels
        
    async def sync_invite_links(self):
        """Безпечна синхронізація invite links (тільки власні)"""
        print("Синхронізація invite links...")
        
        me = await self.client.get_me()
        print(f"Користувач: {me.first_name} (ID: {me.id})")
        
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Отримуємо всі канали з БД або використовуємо поточні діалоги
        try:
            cursor.execute('SELECT id, title FROM channels WHERE is_admin = 1 OR is_creator = 1')
            channels = cursor.fetchall()
        except:
            # Якщо таблиці каналів немає, працюємо з діалогами
            channels = []
            async for dialog in self.client.iter_dialogs():
                if hasattr(dialog.entity, 'megagroup') or hasattr(dialog.entity, 'broadcast'):
                    try:
                        participant = await self.client.get_permissions(dialog.entity, me)
                        if participant.is_admin or participant.is_creator:
                            channels.append((dialog.entity.id, dialog.entity.title))
                    except:
                        continue
        
        total_links = 0
        updated_count = 0
        new_count = 0
        
        for channel_id, channel_title in channels:
            try:
                entity = await self.client.get_entity(int(channel_id))
                
                # Отримуємо тільки МОЇ invite links
                invites = await self.client(GetExportedChatInvitesRequest(
                    peer=entity,
                    admin_id=me,  # Тільки мої посилання
                    limit=50
                ))
                
                channel_links = 0
                
                for invite in invites.invites:
                    # Додаткова перевірка - тільки мої посилання
                    if hasattr(invite, 'admin_id') and invite.admin_id != me.id:
                        continue
                    
                    link_data = {
                        'link': invite.link,
                        'title': getattr(invite, 'title', '') or 'Без назви',
                        'usage_count': getattr(invite, 'usage', 0) or 0,
                        'usage_limit': getattr(invite, 'usage_limit', 0) or 0,
                        'created_date': invite.date.isoformat(),
                        'expire_date': invite.expire_date.isoformat() if invite.expire_date else None,
                        'is_active': not getattr(invite, 'revoked', False),
                        'creator_user_id': me.id,
                        'sync_date': datetime.now().isoformat()
                    }
                    
                    # Безпечне збереження в БД (зберігаємо існуючі дані)
                    cursor.execute('SELECT id, users_in_db FROM invite_links WHERE link = ?', (link_data['link'],))
                    existing = cursor.fetchone()
                    
                    if existing:
                        existing_id, users_in_db = existing
                        # Оновлюємо тільки деякі поля, зберігаючи існуючі дані
                        cursor.execute('''
                            UPDATE invite_links SET 
                                usage_count = ?, is_active = ?, expire_date = ?, 
                                title = ?, usage_limit = ?
                            WHERE link = ?
                        ''', (
                            link_data['usage_count'], link_data['is_active'], 
                            link_data['expire_date'], link_data['title'],
                            link_data['usage_limit'], link_data['link']
                        ))
                        updated_count += 1
                        print(f"    Оновлено: {link_data['title']} (користувачів: {users_in_db or 0})")
                    else:
                        # Додаємо нове посилання
                        cursor.execute('''
                            INSERT INTO invite_links 
                            (link, title, usage_count, usage_limit, created_date, expire_date,
                             is_active, creator_user_id, users_in_db)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            link_data['link'], link_data['title'],
                            link_data['usage_count'], link_data['usage_limit'], 
                            link_data['created_date'], link_data['expire_date'],
                            link_data['is_active'], link_data['creator_user_id'], 0
                        ))
                        new_count += 1
                        print(f"    Додано: {link_data['title']}")
                    
                    channel_links += 1
                
                if channel_links > 0:
                    print(f"  {channel_title}: {channel_links} посилань")
                total_links += channel_links
                
            except Exception as e:
                print(f"  Помилка {channel_title}: {e}")
        
        # Оновлюємо кількість користувачів для кожного посилання
        self._update_users_count(cursor)
        
        conn.commit()
        conn.close()
        
        print(f"Посилань оновлено: {updated_count}, нових: {new_count}")
        return total_links
    
    def _update_users_count(self, cursor):
        """Оновлення кількості користувачів для кожного посилання"""
        try:
            cursor.execute('''
                UPDATE invite_links 
                SET users_in_db = (
                    SELECT COUNT(*) 
                    FROM users 
                    WHERE users.invite_link = invite_links.link
                )
            ''')
            print("  Оновлено кількість користувачів для посилань")
        except Exception as e:
            print(f"  Помилка оновлення кількості користувачів: {e}")
        
    async def full_sync(self):
        """Повна безпечна синхронізація"""
        print("Початок повної синхронізації...")
        
        self.init_database()
        await self.start()
        
        try:
            # Показуємо інформацію про поточного користувача
            me = await self.client.get_me()
            print(f"Поточний користувач: {me.first_name} (@{me.username}) ID: {me.id}")
            
            channels = await self.sync_admin_channels()
            links_count = await self.sync_invite_links()
            
            print("Синхронізація завершена успішно!")
            print(f"Результат: {len(channels)} каналів, {links_count} посилань")
            
        except Exception as e:
            print(f"Помилка синхронізації: {e}")
            raise
            
        finally:
            await self.stop()

# Функції для використання у Flask
async def sync_telegram_data():
    """Синхронізація для Flask API"""
    sync = TelegramSync()
    await sync.full_sync()
    
def sync_data_blocking():
    """Блокуюча версія для Flask"""
    try:
        asyncio.run(sync_telegram_data())
        return True
    except Exception as e:
        print(f"Помилка синхронізації: {e}")
        return False

# Швидка синхронізація тільки посилань
async def sync_links_only():
    """Швидка синхронізація тільки invite links"""
    sync = TelegramSync()
    sync.init_database()
    await sync.start()
    try:
        await sync.sync_invite_links()
    finally:
        await sync.stop()

def sync_links_blocking():
    """Блокуюча версія для швидкої синхронізації"""
    try:
        asyncio.run(sync_links_only())
        return True
    except Exception as e:
        print(f"Помилка синхронізації посилань: {e}")
        return False

if __name__ == "__main__":
    # Запуск повної синхронізації
    asyncio.run(sync_telegram_data())
