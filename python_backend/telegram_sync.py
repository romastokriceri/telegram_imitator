# telegram_sync.py - v2.0
# Зміни: emoji_status_id, аватари при sync, WAL, один клієнт на весь sync

import asyncio
import sqlite3
import os
from datetime import datetime
from telethon import TelegramClient
from telethon.tl.functions.messages import (
    GetExportedChatInvitesRequest,
    GetCustomEmojiDocumentsRequest,
)
from config import API_ID, API_HASH, PHONE, DATABASE_PATH

try:
    from config import BOT_TOKEN
except ImportError:
    BOT_TOKEN = None

BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
AVATARS_PATH = os.path.join(BASE_DIR, 'static', 'avatars')
EMOJI_PATH   = os.path.join(BASE_DIR, 'static', 'media', 'emoji')

for _p in [AVATARS_PATH, EMOJI_PATH]:
    os.makedirs(_p, exist_ok=True)

# ── Helpers ──────────────────────────────────────────────────────────────────

def _db_connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DATABASE_PATH, timeout=15)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn

async def _download_avatar(client, user, force=False) -> str:
    """Завантажує аватар юзера, повертає шлях. Пропускає якщо вже є."""
    path = os.path.join(AVATARS_PATH, f"{user.id}.jpg")
    if not force and os.path.exists(path):
        return path
    try:
        await client.download_profile_photo(user, file=path)
        return path if os.path.exists(path) else ''
    except Exception as e:
        print(f"    Avatar {user.id}: {e}")
        return ''

async def _download_emoji(client, emoji_id: int) -> str:
    """Завантажує .tgs файл premium emoji. Повертає шлях."""
    path = os.path.join(EMOJI_PATH, f"{emoji_id}.tgs")
    if os.path.exists(path):
        return path
    try:
        docs = await client(GetCustomEmojiDocumentsRequest([emoji_id]))
        if docs:
            await client.download_file(docs[0], path)
            return path
    except Exception as e:
        print(f"    Emoji {emoji_id}: {e}")
    return ''

def _get_emoji_status_id(user) -> int | None:
    """Витягує document_id emoji-статусу якщо є"""
    try:
        es = getattr(user, 'emoji_status', None)
        if es:
            return getattr(es, 'document_id', None)
    except Exception:
        pass
    return None

# ════════════════════════════════════════════════════════════════════════════
class TelegramSync:
    def __init__(self):
        # Один клієнт на весь lifecycle sync
        self.client = TelegramClient('session', API_ID, API_HASH)

    async def start(self):
        if BOT_TOKEN:
            await self.client.start(bot_token=BOT_TOKEN)
        else:
            await self.client.start(phone=lambda: PHONE)

    async def stop(self):
        await self.client.disconnect()

    def init_database(self):
        try:
            from database_migration import migrate_database
            migrate_database()
        except ImportError:
            self._create_basic_tables()

    def _create_basic_tables(self):
        conn = _db_connect()
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT DEFAULT '', first_name TEXT DEFAULT '',
                last_name TEXT DEFAULT '', phone TEXT DEFAULT '',
                join_date TEXT NOT NULL, last_seen TEXT DEFAULT '',
                avatar_path TEXT DEFAULT '', is_premium INTEGER DEFAULT 0,
                is_bot INTEGER DEFAULT 0, invite_link TEXT DEFAULT '',
                is_admin INTEGER DEFAULT 0, channel_id INTEGER,
                emoji_status_id INTEGER
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS invite_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                link TEXT UNIQUE NOT NULL, title TEXT DEFAULT '',
                usage_count INTEGER DEFAULT 0, usage_limit INTEGER DEFAULT 0,
                created_date TEXT NOT NULL, expire_date TEXT,
                is_active INTEGER DEFAULT 1, creator_user_id INTEGER,
                users_in_db INTEGER DEFAULT 0, channel_id INTEGER
            )
        ''')
        conn.commit()
        conn.close()

    # ── Sync каналів ─────────────────────────────────────────────────────────
    async def sync_admin_channels(self) -> list:
        print("Синхронізація каналів...")
        me = await self.client.get_me()
        admin_channels = []

        async for dialog in self.client.iter_dialogs():
            entity = dialog.entity
            if not (hasattr(entity, 'megagroup') or hasattr(entity, 'broadcast')):
                continue
            try:
                participant = await self.client.get_permissions(entity, me)
                if participant.is_admin or participant.is_creator:
                    admin_channels.append({
                        'id':                 entity.id,
                        'title':              entity.title,
                        'username':           getattr(entity, 'username', None),
                        'participants_count': getattr(entity, 'participants_count', 0),
                        'is_private':         getattr(entity, 'username', None) is None,
                        'is_admin':           participant.is_admin,
                        'is_creator':         participant.is_creator,
                        'sync_date':          datetime.now().isoformat(),
                    })
            except Exception as e:
                print(f"  Помилка {entity.title}: {e}")

        conn = _db_connect()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY, title TEXT NOT NULL,
                username TEXT, participants_count INTEGER DEFAULT 0,
                is_private INTEGER DEFAULT 1, is_admin INTEGER DEFAULT 0,
                is_creator INTEGER DEFAULT 0, sync_date TEXT NOT NULL,
                description TEXT DEFAULT '', stars_balance INTEGER DEFAULT 0,
                linked_chat_id INTEGER
            )
        ''')

        updated = new = 0
        for ch in admin_channels:
            cursor.execute('SELECT COUNT(*) FROM channels WHERE id=?', (ch['id'],))
            if cursor.fetchone()[0] > 0:
                cursor.execute('''
                    UPDATE channels SET title=?, username=?, participants_count=?,
                        is_admin=?, is_creator=?, sync_date=?
                    WHERE id=?
                ''', (ch['title'], ch['username'], ch['participants_count'],
                      ch['is_admin'], ch['is_creator'], ch['sync_date'], ch['id']))
                updated += 1
            else:
                cursor.execute('''
                    INSERT INTO channels
                    (id, title, username, participants_count, is_private,
                     is_admin, is_creator, sync_date)
                    VALUES (?,?,?,?,?,?,?,?)
                ''', (ch['id'], ch['title'], ch['username'], ch['participants_count'],
                      ch['is_private'], ch['is_admin'], ch['is_creator'], ch['sync_date']))
                new += 1
            print(f"  {'Оновлено' if updated else 'Додано'}: {ch['title']}")

        conn.commit()
        conn.close()
        print(f"Каналів оновлено: {updated}, нових: {new}")
        return admin_channels

    # ── Sync invite links ─────────────────────────────────────────────────────
    async def sync_invite_links(self) -> int:
        print("Синхронізація invite links...")
        me = await self.client.get_me()

        conn = _db_connect()
        cursor = conn.cursor()

        # Список каналів де адмін
        try:
            cursor.execute('SELECT id, title FROM channels WHERE is_admin=1 OR is_creator=1')
            channels = cursor.fetchall()
        except Exception:
            channels = []

        if not channels:
            # Fallback: беремо з діалогів
            async for dialog in self.client.iter_dialogs():
                if hasattr(dialog.entity, 'megagroup') or hasattr(dialog.entity, 'broadcast'):
                    try:
                        p = await self.client.get_permissions(dialog.entity, me)
                        if p.is_admin or p.is_creator:
                            channels.append((dialog.entity.id, dialog.entity.title))
                    except Exception:
                        continue

        total = updated = new = 0

        for channel_id, channel_title in channels:
            try:
                entity = await self.client.get_entity(int(channel_id))

                # Всі посилання (не тільки мої) — для повного відображення
                invites = await self.client(GetExportedChatInvitesRequest(
                    peer=entity,
                    admin_id=me,
                    limit=100,
                ))

                for invite in invites.invites:
                    link_data = {
                        'link':             invite.link,
                        'title':            getattr(invite, 'title', '') or '',
                        'usage_count':      getattr(invite, 'usage', 0) or 0,
                        'usage_limit':      getattr(invite, 'usage_limit', 0) or 0,
                        'created_date':     invite.date.isoformat(),
                        'expire_date':      invite.expire_date.isoformat() if invite.expire_date else None,
                        'is_active':        not getattr(invite, 'revoked', False),
                        'creator_user_id':  me.id,
                        'channel_id':       channel_id,
                    }

                    cursor.execute('SELECT id FROM invite_links WHERE link=?', (link_data['link'],))
                    existing = cursor.fetchone()

                    if existing:
                        cursor.execute('''
                            UPDATE invite_links SET
                                usage_count=?, is_active=?, expire_date=?,
                                title=?, usage_limit=?, channel_id=?
                            WHERE link=?
                        ''', (link_data['usage_count'], link_data['is_active'],
                              link_data['expire_date'], link_data['title'],
                              link_data['usage_limit'], channel_id, link_data['link']))
                        updated += 1
                    else:
                        cursor.execute('''
                            INSERT INTO invite_links
                            (link, title, usage_count, usage_limit, created_date,
                             expire_date, is_active, creator_user_id, users_in_db, channel_id)
                            VALUES (?,?,?,?,?,?,?,?,?,?)
                        ''', (link_data['link'], link_data['title'],
                              link_data['usage_count'], link_data['usage_limit'],
                              link_data['created_date'], link_data['expire_date'],
                              link_data['is_active'], link_data['creator_user_id'],
                              0, channel_id))
                        new += 1

                    total += 1

                print(f"  {channel_title}: {len(invites.invites)} посилань")

            except Exception as e:
                print(f"  Помилка {channel_title}: {e}")

        self._update_users_count(cursor)
        conn.commit()
        conn.close()
        print(f"Посилань оновлено: {updated}, нових: {new}")
        return total

    def _update_users_count(self, cursor):
        try:
            cursor.execute('''
                UPDATE invite_links
                SET users_in_db = (
                    SELECT COUNT(*) FROM users
                    WHERE users.invite_link = invite_links.link
                )
            ''')
        except Exception as e:
            print(f"  users_count error: {e}")

    # ── Sync учасників по invite link (з аватарами + emoji) ──────────────────
    async def sync_link_members(self, link: str, channel_id: int = None) -> int:
        """
        Завантажує учасників що зайшли по конкретному посиланню.
        Зберігає аватари на диск і emoji_status_id в БД.
        """
        from telethon.tl.functions.messages import GetChatInviteImportersRequest

        print(f"Sync members for link: {link}")

        conn = _db_connect()
        cursor = conn.cursor()

        if not channel_id:
            cursor.execute("SELECT channel_id FROM invite_links WHERE link=? LIMIT 1", (link,))
            row = cursor.fetchone()
            channel_id = row[0] if row and row[0] else None

        if not channel_id:
            cursor.execute("SELECT id FROM channels WHERE is_creator=1 LIMIT 1")
            row = cursor.fetchone()
            channel_id = row[0] if row else None

        if not channel_id:
            print("  Cannot determine channel_id")
            conn.close()
            return 0

        entity = await self.client.get_entity(int(channel_id))

        result = await self.client(GetChatInviteImportersRequest(
            peer=entity,
            link=link,
            offset_date=None,
            offset_user=None,
            limit=200,
        ))

        saved = 0
        for i, imp in enumerate(result.importers):
            user       = imp.user
            join_date  = imp.date.isoformat()

            # Аватар
            avatar_path = await _download_avatar(self.client, user)

            # Emoji статус
            emoji_id = _get_emoji_status_id(user)
            if emoji_id:
                await _download_emoji(self.client, emoji_id)

            cursor.execute('''
                INSERT OR REPLACE INTO users
                (user_id, username, first_name, last_name, join_date,
                 avatar_path, is_premium, is_bot, invite_link,
                 is_admin, channel_id, emoji_status_id)
                VALUES (?,?,?,?,?,?,?,?,?,0,?,?)
            ''', (
                user.id,
                getattr(user, 'username', '') or '',
                getattr(user, 'first_name', '') or '',
                getattr(user, 'last_name', '') or '',
                join_date,
                avatar_path,
                int(getattr(user, 'premium', False)),
                int(getattr(user, 'bot', False)),
                link,
                channel_id,
                emoji_id,
            ))
            saved += 1

            # Throttle кожні 10 юзерів
            if i % 10 == 9:
                await asyncio.sleep(0.5)

        self._update_users_count(cursor)
        conn.commit()
        conn.close()
        print(f"  Збережено {saved} учасників")
        return saved

    # ── Повний sync ───────────────────────────────────────────────────────────
    async def full_sync(self):
        print("Початок повної синхронізації...")
        self.init_database()
        await self.start()

        try:
            me = await self.client.get_me()
            print(f"Акаунт: {me.first_name} (@{me.username}) ID: {me.id}")

            # Зберігаємо bot_user_id для flask_api
            with open('bot_user_id.txt', 'w') as f:
                f.write(str(me.id))

            channels   = await self.sync_admin_channels()
            links_count = await self.sync_invite_links()

            print(f"✓ {len(channels)} каналів, {links_count} посилань")

        except Exception as e:
            print(f"Помилка sync: {e}")
            raise
        finally:
            await self.stop()

# ── Публічні функції для Flask / run.py ──────────────────────────────────────

async def sync_telegram_data():
    sync = TelegramSync()
    await sync.full_sync()

def sync_data_blocking() -> bool:
    try:
        asyncio.run(sync_telegram_data())
        return True
    except Exception as e:
        print(f"sync_data_blocking error: {e}")
        return False

async def sync_links_only():
    sync = TelegramSync()
    sync.init_database()
    await sync.start()
    try:
        await sync.sync_invite_links()
    finally:
        await sync.stop()

def sync_links_blocking() -> bool:
    try:
        asyncio.run(sync_links_only())
        return True
    except Exception as e:
        print(f"sync_links_blocking error: {e}")
        return False

async def sync_link_members_async(link: str, channel_id: int = None) -> int:
    """Для прямого виклику з інших модулів"""
    sync = TelegramSync()
    sync.init_database()
    await sync.start()
    try:
        return await sync.sync_link_members(link, channel_id)
    finally:
        await sync.stop()

def sync_link_members_blocking(link: str, channel_id: int = None) -> int:
    try:
        return asyncio.run(sync_link_members_async(link, channel_id))
    except Exception as e:
        print(f"sync_link_members_blocking error: {e}")
        return 0

if __name__ == "__main__":
    asyncio.run(sync_telegram_data())