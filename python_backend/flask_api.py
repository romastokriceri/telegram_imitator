# flask_api.py - REST API v3.0
# Нові ендпоінти: channel/info, invite-links members, media (avatars/emoji/stickers), recent-actions, async sync

from flask import Flask, jsonify, request, send_from_directory, send_file
from flask_cors import CORS
import sqlite3
import json
import os
import threading
import time
import uuid
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ── Конфіг ──────────────────────────────────────────────────────────────────
try:
    from config import *
    ACTUAL_BOT_USER_ID = BOT_USER_ID[0] if isinstance(BOT_USER_ID, tuple) else BOT_USER_ID
except ImportError:
    DATABASE_PATH   = os.path.join(BASE_DIR, 'analytics.db')
    FLASK_HOST      = '0.0.0.0'
    FLASK_PORT      = 8000
    FLASK_DEBUG     = False
    FLASK_USE_RELOADER = False
    AVATARS_PATH    = os.path.join(BASE_DIR, 'static', 'avatars')
    ACTUAL_BOT_USER_ID = None

MEDIA_PATH   = os.path.join(BASE_DIR, 'static', 'media')
EMOJI_PATH   = os.path.join(MEDIA_PATH, 'emoji')
STICKER_PATH = os.path.join(MEDIA_PATH, 'stickers')

for _p in [MEDIA_PATH, EMOJI_PATH, STICKER_PATH]:
    os.makedirs(_p, exist_ok=True)

app = Flask(__name__)
CORS(app)

# ── Черга фонових задач ──────────────────────────────────────────────────────
_tasks: dict = {}   # task_id -> {status, result, error, started_at}

def _run_task(task_id: str, fn, *args, **kwargs):
    _tasks[task_id]['status'] = 'running'
    _tasks[task_id]['started_at'] = time.time()
    try:
        result = fn(*args, **kwargs)
        _tasks[task_id]['status'] = 'done'
        _tasks[task_id]['result'] = result
    except Exception as e:
        _tasks[task_id]['status'] = 'error'
        _tasks[task_id]['error'] = str(e)

def enqueue(fn, *args, **kwargs) -> str:
    task_id = str(uuid.uuid4())[:8]
    _tasks[task_id] = {'status': 'queued', 'result': None, 'error': None, 'started_at': None}
    t = threading.Thread(target=_run_task, args=(task_id, fn, *args), kwargs=kwargs, daemon=True)
    t.start()
    return task_id

# ── DB helpers ───────────────────────────────────────────────────────────────
def get_db_connection():
    if not os.path.exists(DATABASE_PATH):
        try:
            from database_migration import migrate_database
            migrate_database()
        except ImportError:
            pass

    conn = sqlite3.connect(DATABASE_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    # WAL mode — усуває блокування при одночасному читанні/записі
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA cache_size=10000")
    return conn

def get_current_bot_user_id():
    try:
        if os.path.exists('bot_user_id.txt'):
            val = open('bot_user_id.txt').read().strip()
            if val:
                return int(val)
    except Exception:
        pass
    try:
        return int(ACTUAL_BOT_USER_ID)
    except Exception:
        return None

# ── Simple in-memory cache ───────────────────────────────────────────────────
_cache: dict = {}

def cache_get(key: str, ttl: int = 60):
    if key in _cache:
        if time.time() - _cache[key]['t'] < ttl:
            return _cache[key]['v']
    return None

def cache_set(key: str, value):
    _cache[key] = {'t': time.time(), 'v': value}

# ════════════════════════════════════════════════════════════════════════════
# ІСНУЮЧІ ЕНДПОІНТИ (збережені + покращені)
# ════════════════════════════════════════════════════════════════════════════

@app.route('/api/status', methods=['GET'])
def get_status():
    return jsonify({
        'success': True,
        'status': 'running',
        'database': os.path.exists(DATABASE_PATH),
        'api_version': '3.0'
    })

@app.route('/api/task/<task_id>', methods=['GET'])
def get_task_status(task_id):
    """Статус фонової задачі"""
    task = _tasks.get(task_id)
    if not task:
        return jsonify({'success': False, 'error': 'Task not found'}), 404
    return jsonify({'success': True, 'task_id': task_id, **task})

@app.route('/api/sync-telegram', methods=['POST'])
def sync_telegram():
    """Асинхронний sync — одразу повертає task_id, не блокує Flask"""
    from telegram_sync import sync_data_blocking
    task_id = enqueue(sync_data_blocking)
    return jsonify({'success': True, 'task_id': task_id, 'message': 'Sync started in background'})

@app.route('/api/sync-links', methods=['POST'])
def sync_links():
    """Швидкий sync тільки посилань"""
    from telegram_sync import sync_links_blocking
    task_id = enqueue(sync_links_blocking)
    return jsonify({'success': True, 'task_id': task_id, 'message': 'Links sync started'})

@app.route('/api/users', methods=['GET'])
def get_users():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        limit        = request.args.get('limit', 100, type=int)
        invite_link  = request.args.get('invite_link')
        channel_id   = request.args.get('channel_id', type=int)
        include_admins = str(request.args.get('include_admins', '0')).lower() in ('1','true','yes','on')

        query = "SELECT * FROM users"
        params, filters = [], []

        if invite_link:
            filters.append("invite_link = ?");  params.append(invite_link)
        if channel_id is not None:
            filters.append("channel_id = ?");   params.append(channel_id)
        if not include_admins:
            filters.append("COALESCE(is_admin,0) = 0")

        if filters:
            query += " WHERE " + " AND ".join(filters)
        query += " ORDER BY join_date DESC"
        if limit:
            query += " LIMIT ?";  params.append(limit)

        cursor.execute(query, params)
        users_list = []
        for u in cursor.fetchall():
            users_list.append({
                'id':          u['user_id'],
                'name':        f"{u['first_name'] or ''} {u['last_name'] or ''}".strip(),
                'username':    u['username'] or '',
                'joinDate':    u['join_date'] or '',
                'lastSeen':    u['last_seen'] or '',
                'avatarPath':  os.path.basename(u['avatar_path']) if u['avatar_path'] else '',
                'isPremium':   bool(u['is_premium']),
                'isBot':       bool(u['is_bot']),
                'isAdmin':     bool(u['is_admin'] if 'is_admin' in u.keys() else 0),
                'inviteLink':  u['invite_link'] or '',
                'channelId':   u['channel_id'] if 'channel_id' in u.keys() else None,
                'emojiStatusId': u['emoji_status_id'] if 'emoji_status_id' in u.keys() else None,
            })
        conn.close()
        return jsonify({'success': True, 'count': len(users_list), 'users': users_list})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/admins', methods=['GET'])
def get_admins():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE is_admin = 1 ORDER BY first_name")
        admins_list = []
        for a in cursor.fetchall():
            admins_list.append({
                'id':         a['user_id'],
                'name':       f"{a['first_name'] or ''} {a['last_name'] or ''}".strip(),
                'username':   a['username'] or '',
                'avatarPath': os.path.basename(a['avatar_path']) if a['avatar_path'] else '',
                'joinDate':   a['join_date'],
                'isPremium':  bool(a['is_premium']),
                'emojiStatusId': a['emoji_status_id'] if 'emoji_status_id' in a.keys() else None,
            })
        conn.close()
        return jsonify({'success': True, 'count': len(admins_list), 'admins': admins_list})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/channels', methods=['GET'])
def get_channels():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='channels'")
        if not cursor.fetchone():
            conn.close()
            return jsonify({'success': True, 'channels': []})

        cursor.execute('SELECT * FROM channels WHERE is_admin=1 OR is_creator=1 ORDER BY title')
        channels_list = []
        for ch in cursor.fetchall():
            d = dict(ch)
            channels_list.append({
                'id':                d['id'],
                'title':             d.get('title', f"Channel {d['id']}"),
                'username':          d.get('username', ''),
                'participantsCount': d.get('participants_count', 0),
                'isCreator':         bool(d.get('is_creator', 0)),
            })
        conn.close()
        return jsonify({'success': True, 'channels': channels_list})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/invite-links', methods=['GET'])
def get_invite_links():
    try:
        bot_id          = get_current_bot_user_id()
        channel_id      = request.args.get('channel_id', type=int)
        only_with_users = str(request.args.get('only_with_users', '0')).lower() in ('1','true','yes','on')
        mine_only       = str(request.args.get('mine_only', '0')).lower() in ('1','true','yes','on')

        conn = get_db_connection()
        cursor = conn.cursor()

        # ── Діагностика: що реально в БД ────────────────────────────────────
        # Перевіряємо чи є channel_id в invite_links взагалі
        cursor.execute("PRAGMA table_info(invite_links)")
        il_columns = [r[1] for r in cursor.fetchall()]
        has_channel_id = 'channel_id' in il_columns

        # users_in_db рахуємо двома способами:
        # 1) через users.invite_link (старий спосіб)
        # 2) через il.usage_count (реальна цифра з Telegram) — як fallback
        # Беремо MAX з обох щоб показати правдивіший результат
        query = f'''
            SELECT il.link, il.title, il.usage_count, il.usage_limit,
                   il.created_date, il.is_active, il.expire_date, il.creator_user_id,
                   {'il.channel_id,' if has_channel_id else 'NULL as channel_id,'}
                   ch.title as channel_title,
                   u.first_name as creator_first_name, u.last_name as creator_last_name,
                   u.username as creator_username, u.avatar_path as creator_avatar,
                   COUNT(DISTINCT usr.user_id) as users_in_db,
                   COALESCE(il.usage_count, 0) as tg_usage_count
            FROM invite_links il
            LEFT JOIN users u    ON il.creator_user_id = u.user_id
            LEFT JOIN users usr  ON (
                usr.invite_link = il.link
                OR usr.invite_link = REPLACE(il.link, 'https://t.me/+', 't.me/+')
                OR REPLACE(usr.invite_link, 'https://t.me/+', 't.me/+') = REPLACE(il.link, 'https://t.me/+', 't.me/+')
            )
            {'LEFT JOIN channels ch ON il.channel_id = ch.id' if has_channel_id else 'LEFT JOIN channels ch ON 0'}
        '''

        params, filters = [], []
        if mine_only and bot_id is not None:
            filters.append("il.creator_user_id = ?");  params.append(bot_id)
        if channel_id is not None and has_channel_id:
            # channel_id може бути NULL для старих записів — показуємо і ті і ті
            filters.append("(il.channel_id = ? OR il.channel_id IS NULL)"); params.append(channel_id)
        if filters:
            query += " WHERE " + " AND ".join(filters)

        query += '''
            GROUP BY il.link, il.title, il.usage_count, il.usage_limit,
                     il.created_date, il.is_active, il.expire_date, il.creator_user_id,
                     il.channel_id, ch.title,
                     u.first_name, u.last_name, u.username, u.avatar_path
        '''
        if only_with_users:
            query += ' HAVING COUNT(DISTINCT usr.user_id) > 0 OR COALESCE(il.usage_count, 0) > 0'
        query += ' ORDER BY il.created_date DESC'

        cursor.execute(query, params)
        links = []
        for row in cursor.fetchall():
            creator_name = f"{row['creator_first_name'] or ''} {row['creator_last_name'] or ''}".strip()
            if not creator_name and row['creator_username']:
                creator_name = row['creator_username']

            # Показуємо MAX з: юзерів в БД та usage_count з Telegram
            users_in_db  = row['users_in_db'] or 0
            tg_count     = row['tg_usage_count'] or 0
            display_count = max(users_in_db, tg_count)

            links.append({
                'link':           row['link'],
                'title':          row['title'] or '',
                'usageCount':     tg_count,        # реальна цифра з Telegram
                'usageLimit':     row['usage_limit'] or 0,
                'createdDate':    row['created_date'],
                'isActive':       bool(row['is_active']),
                'expireDate':     row['expire_date'],
                'usersInDb':      users_in_db,     # скільки є в локальній БД
                'displayCount':   display_count,   # що показувати у UI
                'creatorId':      row['creator_user_id'],
                'creatorName':    creator_name or 'Unknown',
                'creatorUsername':row['creator_username'] or '',
                'creatorAvatar':  os.path.basename(row['creator_avatar']) if row['creator_avatar'] else '',
                'channelId':      row['channel_id'],
                'channelTitle':   row['channel_title'] or '',
            })
        conn.close()
        return jsonify({'success': True, 'count': len(links), 'links': links})
    except Exception as e:
        import traceback
        print(f"invite-links error: {traceback.format_exc()}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/invite-links/<path:link>/admin', methods=['PUT'])
def update_link_admin(link):
    try:
        data     = request.get_json()
        admin_id = data.get('admin_id')
        if not admin_id:
            return jsonify({'success': False, 'error': 'admin_id required'}), 400
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM users WHERE user_id=? AND is_admin=1", (admin_id,))
        if not cursor.fetchone():
            return jsonify({'success': False, 'error': 'Admin not found'}), 404
        cursor.execute("UPDATE invite_links SET creator_user_id=? WHERE link=?", (admin_id, link))
        if cursor.rowcount == 0:
            return jsonify({'success': False, 'error': 'Link not found'}), 404
        conn.commit();  conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT invite_link, COUNT(*) as user_count,
                   COUNT(CASE WHEN is_premium=1 THEN 1 END) as premium_count,
                   COUNT(CASE WHEN is_bot=1 THEN 1 END) as bot_count
            FROM users GROUP BY invite_link ORDER BY user_count DESC
        ''')
        links_stats = cursor.fetchall()
        cursor.execute('''
            SELECT COUNT(*) as total_users,
                   COUNT(CASE WHEN is_premium=1 THEN 1 END) as premium_users,
                   COUNT(CASE WHEN is_bot=1 THEN 1 END) as bot_users
            FROM users
        ''')
        total_stats = cursor.fetchone()
        conn.close()
        return jsonify({'success': True, 'total_stats': dict(total_stats),
                        'links_stats': [dict(r) for r in links_stats]})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/export', methods=['GET'])
def export_data():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users ORDER BY join_date DESC")
        users = cursor.fetchall()
        data = {'export_date': datetime.now().isoformat(), 'total_users': len(users),
                'users': [dict(u) for u in users]}
        filename = f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        conn.close()
        return jsonify({'success': True, 'filename': filename, 'message': f'Exported {len(users)} users'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ════════════════════════════════════════════════════════════════════════════
# НОВІ ЕНДПОІНТИ
# ════════════════════════════════════════════════════════════════════════════

# ── 1. Повна інфо каналу ────────────────────────────────────────────────────
@app.route('/api/channel/info', methods=['GET'])
def get_channel_info():
    """
    Повертає повну інфу каналу для відображення 1в1 як у Telegram.
    ?channel_id=...  або перший канал з БД.
    Якщо є кеш — повертає з кешу (TTL 5 хв).
    Якщо треба свіжі дані — додай ?refresh=1
    """
    channel_id = request.args.get('channel_id', type=int)
    refresh    = request.args.get('refresh', '0') == '1'

    cache_key = f'channel_info_{channel_id}'
    if not refresh:
        cached = cache_get(cache_key, ttl=300)
        if cached:
            return jsonify({'success': True, 'cached': True, **cached})

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        if channel_id:
            cursor.execute("SELECT * FROM channels WHERE id=?", (channel_id,))
        else:
            cursor.execute("SELECT * FROM channels WHERE is_creator=1 OR is_admin=1 ORDER BY participants_count DESC LIMIT 1")

        ch = cursor.fetchone()
        if not ch:
            conn.close()
            return jsonify({'success': False, 'error': 'Channel not found'}), 404

        ch_dict = dict(ch)

        # Кількість адмінів
        cursor.execute("SELECT COUNT(*) as cnt FROM users WHERE is_admin=1")
        admin_count = cursor.fetchone()['cnt']

        # Кількість підписників у БД
        cursor.execute("SELECT COUNT(*) as cnt FROM users WHERE COALESCE(is_admin,0)=0")
        subscribers_count = cursor.fetchone()['cnt']

        # Кількість invite links
        cursor.execute("SELECT COUNT(*) as cnt FROM invite_links WHERE is_active=1")
        active_links = cursor.fetchone()['cnt']

        # Аватар каналу (якщо збережений)
        avatar_file = f"channel_{ch_dict['id']}.jpg"
        avatar_exists = os.path.exists(os.path.join(AVATARS_PATH, avatar_file))

        info = {
            'id':                ch_dict['id'],
            'title':             ch_dict.get('title', ''),
            'username':          ch_dict.get('username', ''),
            'participantsCount': ch_dict.get('participants_count', 0),
            'isPrivate':         bool(ch_dict.get('is_private', 1)),
            'isCreator':         bool(ch_dict.get('is_creator', 0)),
            'syncDate':          ch_dict.get('sync_date', ''),
            'adminCount':        admin_count,
            'subscribersInDb':   subscribers_count,
            'activeLinksCount':  active_links,
            'avatarUrl':         f"/api/avatars/{avatar_file}" if avatar_exists else None,
            # Поля для розширеного відображення (заповнюються після sync_channel_full)
            'description':       ch_dict.get('description', ''),
            'starsBalance':      ch_dict.get('stars_balance', 0),
            'linkedChatId':      ch_dict.get('linked_chat_id', None),
        }

        cache_set(cache_key, info)
        conn.close()
        return jsonify({'success': True, 'cached': False, 'info': info})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/channel/sync-full', methods=['POST'])
def sync_channel_full():
    """
    Запускає повний sync каналу через Telethon (GetFullChannelRequest).
    Зберігає description, stars_balance, linked_chat в channels таблицю.
    Асинхронний — повертає task_id.
    """
    channel_id = request.json.get('channel_id') if request.json else None

    def _do_sync():
        import asyncio
        from telethon import TelegramClient
        from telethon.tl.functions.channels import GetFullChannelRequest
        try:
            from config import API_ID, API_HASH, PHONE
        except ImportError:
            raise RuntimeError("config.py not found")

        async def run():
            client = TelegramClient('session', API_ID, API_HASH)
            await client.start(phone=lambda: PHONE)
            try:
                entity = await client.get_entity(int(channel_id)) if channel_id else None
                if not entity:
                    # Беремо перший адмін-канал
                    me = await client.get_me()
                    async for d in client.iter_dialogs():
                        if hasattr(d.entity, 'broadcast'):
                            try:
                                p = await client.get_permissions(d.entity, me)
                                if p.is_admin or p.is_creator:
                                    entity = d.entity
                                    break
                            except:
                                continue

                if not entity:
                    return {'error': 'No channel found'}

                full = await client(GetFullChannelRequest(entity))
                fc   = full.full_chat

                conn = sqlite3.connect(DATABASE_PATH)
                # Додаємо колонки якщо не існують (безпечно)
                for col, typ in [('description','TEXT'), ('stars_balance','INTEGER'),
                                  ('linked_chat_id','INTEGER')]:
                    try:
                        conn.execute(f"ALTER TABLE channels ADD COLUMN {col} {typ} DEFAULT ''")
                    except:
                        pass
                conn.execute('''
                    UPDATE channels SET
                        description=?, stars_balance=?, linked_chat_id=?,
                        participants_count=?
                    WHERE id=?
                ''', (
                    getattr(fc, 'about', ''),
                    getattr(fc, 'stars_balance', 0) or 0,
                    getattr(fc, 'linked_chat_id', None),
                    getattr(full.chats[0], 'participants_count', 0),
                    entity.id,
                ))
                conn.commit();  conn.close()
                return {'channel_id': entity.id, 'description': getattr(fc,'about',''),
                        'stars': getattr(fc,'stars_balance',0) or 0}
            finally:
                await client.disconnect()

        return asyncio.run(run())

    task_id = enqueue(_do_sync)
    return jsonify({'success': True, 'task_id': task_id})

# ── 2. Учасники конкретного invite link ─────────────────────────────────────
@app.route('/api/invite-links/<path:link>/members', methods=['GET'])
def get_link_members(link):
    """
    Повертає список користувачів що зайшли по конкретному посиланню.
    Спочатку шукає в БД. Якщо ?fetch=1 — іде в Telegram (GetChatInviteImportersRequest).
    """
    fetch_from_tg = request.args.get('fetch', '0') == '1'

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Шукаємо в БД (users.invite_link)
        cursor.execute('''
            SELECT u.user_id, u.first_name, u.last_name, u.username,
                   u.avatar_path, u.join_date, u.is_premium, u.is_bot,
                   u.emoji_status_id
            FROM users u
            WHERE u.invite_link = ?
            ORDER BY u.join_date DESC
        ''', (link,))

        members = []
        for u in cursor.fetchall():
            avatar_file = os.path.basename(u['avatar_path']) if u['avatar_path'] else ''
            members.append({
                'id':          u['user_id'],
                'name':        f"{u['first_name'] or ''} {u['last_name'] or ''}".strip(),
                'username':    u['username'] or '',
                'joinDate':    u['join_date'] or '',
                'avatarUrl':   f"/api/avatars/{avatar_file}" if avatar_file else None,
                'isPremium':   bool(u['is_premium']),
                'isBot':       bool(u['is_bot']),
                'emojiStatusId': u['emoji_status_id'] if 'emoji_status_id' in u.keys() else None,
                'emojiUrl':    f"/media/emoji/{u['emoji_status_id']}.tgs"
                               if ('emoji_status_id' in u.keys() and u['emoji_status_id']) else None,
            })
        conn.close()

        result = {'success': True, 'link': link, 'count': len(members), 'members': members}

        # Якщо треба свіжі дані з Telegram
        if fetch_from_tg:
            task_id = enqueue(_fetch_link_members_from_tg, link)
            result['fetch_task_id'] = task_id
            result['message'] = 'Fetching fresh data from Telegram in background'

        return jsonify(result)

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

def _fetch_link_members_from_tg(link: str):
    """Фонова задача: тягне учасників по посиланню з Telegram і зберігає в БД"""
    import asyncio
    from telethon import TelegramClient
    from telethon.tl.functions.messages import GetChatInviteImportersRequest

    try:
        from config import API_ID, API_HASH, PHONE
    except ImportError:
        raise RuntimeError("config.py not found")

    async def run():
        client = TelegramClient('session', API_ID, API_HASH)
        await client.start(phone=lambda: PHONE)
        try:
            # Знаходимо канал по посиланню
            conn = sqlite3.connect(DATABASE_PATH, timeout=10)
            conn.execute("PRAGMA journal_mode=WAL")
            cursor = conn.cursor()

            cursor.execute("SELECT channel_id FROM invite_links WHERE link=? LIMIT 1", (link,))
            row = cursor.fetchone()
            if not row or not row[0]:
                # Спробуємо перший адмін-канал
                cursor.execute("SELECT id FROM channels WHERE is_creator=1 LIMIT 1")
                row2 = cursor.fetchone()
                channel_id = row2[0] if row2 else None
            else:
                channel_id = row[0]

            if not channel_id:
                conn.close()
                return {'error': 'Cannot determine channel'}

            entity = await client.get_entity(int(channel_id))

            # Витягуємо importers
            result = await client(GetChatInviteImportersRequest(
                peer=entity,
                link=link,
                offset_date=None,
                offset_user=None,
                limit=200,
            ))

            saved = 0
            for imp in result.importers:
                user = imp.user
                join_date = imp.date.isoformat()

                # Завантажуємо аватар
                avatar_file = f"{user.id}.jpg"
                avatar_path = os.path.join(AVATARS_PATH, avatar_file)
                if not os.path.exists(avatar_path):
                    try:
                        await client.download_profile_photo(user, file=avatar_path)
                    except:
                        avatar_path = ''

                # Emoji статус
                emoji_status_id = None
                if hasattr(user, 'emoji_status') and user.emoji_status:
                    emoji_status_id = getattr(user.emoji_status, 'document_id', None)
                    if emoji_status_id:
                        await _download_emoji(client, emoji_status_id)

                cursor.execute('''
                    INSERT OR REPLACE INTO users
                    (user_id, username, first_name, last_name, join_date,
                     avatar_path, is_premium, is_bot, invite_link, emoji_status_id)
                    VALUES (?,?,?,?,?,?,?,?,?,?)
                ''', (
                    user.id,
                    getattr(user, 'username', '') or '',
                    getattr(user, 'first_name', '') or '',
                    getattr(user, 'last_name', '') or '',
                    join_date,
                    avatar_path if os.path.exists(str(avatar_path)) else '',
                    int(getattr(user, 'premium', False)),
                    int(getattr(user, 'bot', False)),
                    link,
                    emoji_status_id,
                ))
                saved += 1

            conn.commit()
            conn.close()
            return {'saved': saved, 'link': link}
        finally:
            await client.disconnect()

    return asyncio.run(run())

async def _download_emoji(client, emoji_id: int):
    """Завантажує .tgs файл premium emoji"""
    path = os.path.join(EMOJI_PATH, f"{emoji_id}.tgs")
    if os.path.exists(path):
        return path
    try:
        from telethon.tl.functions.messages import GetCustomEmojiDocumentsRequest
        docs = await client(GetCustomEmojiDocumentsRequest([emoji_id]))
        if docs:
            await client.download_file(docs[0], path)
    except Exception as e:
        print(f"Emoji download error {emoji_id}: {e}")
    return path

# ── 3. Recent Actions ────────────────────────────────────────────────────────
@app.route('/api/recent-actions', methods=['GET'])
def get_recent_actions():
    """
    Повертає recent actions з БД (якщо є таблиця admin_logs).
    ?fetch=1  — запускає фонову задачу через admin_log_parser.
    ?hours=48 — глибина вибірки при fetch.
    """
    fetch  = request.args.get('fetch', '0') == '1'
    hours  = request.args.get('hours', 48, type=int)
    limit  = request.args.get('limit', 50, type=int)

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Перевіряємо чи є таблиця
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='admin_logs'")
        has_table = cursor.fetchone()

        actions = []
        if has_table:
            cursor.execute('''
                SELECT * FROM admin_logs
                ORDER BY date DESC LIMIT ?
            ''', (limit,))
            for row in cursor.fetchall():
                d = dict(row)
                actions.append(d)

        conn.close()

        result = {'success': True, 'count': len(actions), 'actions': actions}

        if fetch:
            def _do_fetch():
                import subprocess
                import sys
                subprocess.run([sys.executable, 'admin_log_parser.py', 'full', '--hours', str(hours)],
                               capture_output=True)
            task_id = enqueue(_do_fetch)
            result['fetch_task_id'] = task_id

        return jsonify(result)

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ── 4. Media ендпоінти ───────────────────────────────────────────────────────
@app.route('/api/avatars/<filename>')
def serve_avatar(filename):
    """Аватари користувачів"""
    try:
        return send_from_directory(AVATARS_PATH, filename)
    except Exception as e:
        return jsonify({'error': str(e)}), 404

@app.route('/media/avatar/<int:user_id>')
def serve_avatar_by_id(user_id):
    """Аватар по user_id — зручніше для Flutter"""
    for ext in ['jpg', 'jpeg', 'png']:
        path = os.path.join(AVATARS_PATH, f"{user_id}.{ext}")
        if os.path.exists(path):
            return send_file(path)
    return jsonify({'error': 'Avatar not found'}), 404

@app.route('/media/emoji/<int:emoji_id>')
@app.route('/media/emoji/<int:emoji_id>.tgs')
def serve_emoji(emoji_id):
    """
    Повертає emoji файл по ID.
    Підтримує .tgs (Lottie gzip), .webp (статичний), .webm (відео).
    Flutter має перевірити Content-Type щоб знати як рендерити.
    """
    MIME_TYPES = {
        '.tgs':  'application/octet-stream',  # gzip Lottie
        '.webp': 'image/webp',
        '.webm': 'video/webm',
        '.gif':  'image/gif',
    }
    for ext, mime in MIME_TYPES.items():
        path = os.path.join(EMOJI_PATH, f"{emoji_id}{ext}")
        if os.path.exists(path):
            return send_file(path, mimetype=mime)

    # Немає — запускаємо завантаження в фоні
    task_id = enqueue(_download_emoji_blocking, emoji_id)
    return jsonify({'error': 'Not downloaded yet', 'task_id': task_id}), 404

@app.route('/media/emoji/<int:emoji_id>/info')
def emoji_info(emoji_id):
    """Повертає метадані emoji: тип файлу, розмір, URL"""
    MIME_TYPES = {
        '.tgs':  'tgs',
        '.webp': 'webp',
        '.webm': 'webm',
        '.gif':  'gif',
    }
    for ext, fmt in MIME_TYPES.items():
        path = os.path.join(EMOJI_PATH, f"{emoji_id}{ext}")
        if os.path.exists(path):
            return jsonify({
                'success':   True,
                'emoji_id':  emoji_id,
                'format':    fmt,
                'size':      os.path.getsize(path),
                'url':       f"/media/emoji/{emoji_id}",
                'is_animated': fmt in ('tgs', 'webm'),
            })
    return jsonify({'success': False, 'error': 'Not found'}), 404

@app.route('/media/sticker/<int:sticker_id>.tgs')
def serve_sticker(sticker_id):
    """Стікер (качечка та інші) у форматі .tgs"""
    path = os.path.join(STICKER_PATH, f"{sticker_id}.tgs")
    if os.path.exists(path):
        return send_file(path, mimetype='application/octet-stream')
    return jsonify({'error': 'Sticker not found'}), 404

@app.route('/media/stickers/duck', methods=['GET'])
def get_duck_stickers():
    """
    Список всіх завантажених стікерів качечки.
    Якщо ?fetch=1 — завантажує стікер-пак з Telegram.
    """
    fetch = request.args.get('fetch', '0') == '1'

    existing = []
    for f in os.listdir(STICKER_PATH):
        if f.endswith('.tgs'):
            sticker_id = f.replace('.tgs', '')
            existing.append({
                'id':  sticker_id,
                'url': f"/media/sticker/{sticker_id}.tgs"
            })

    result = {'success': True, 'count': len(existing), 'stickers': existing}

    if fetch:
        task_id = enqueue(_fetch_duck_stickers)
        result['fetch_task_id'] = task_id
        result['message'] = 'Downloading duck sticker pack in background'

    return jsonify(result)

def _download_emoji_blocking(emoji_id: int):
    """Завантажує emoji з правильним розширенням (.tgs / .webp / .webm)"""
    import asyncio
    from telethon import TelegramClient
    from telethon.tl.functions.messages import GetCustomEmojiDocumentsRequest
    try:
        from config import API_ID, API_HASH, PHONE
    except ImportError:
        return {'error': 'No config'}

    MIME_EXT = {
        'application/x-tgsticker': '.tgs',
        'video/webm':               '.webm',
        'image/webp':               '.webp',
        'image/gif':                '.gif',
    }

    async def run():
        client = TelegramClient('session', API_ID, API_HASH)
        await client.start(phone=lambda: PHONE)
        try:
            docs = await client(GetCustomEmojiDocumentsRequest([emoji_id]))
            if not docs:
                return {'error': 'No document returned'}
            doc = docs[0]
            ext  = MIME_EXT.get(doc.mime_type, '.bin')
            path = os.path.join(EMOJI_PATH, f"{emoji_id}{ext}")
            if not os.path.exists(path):
                await client.download_file(doc, path)
            return {
                'emoji_id': emoji_id,
                'format':   ext.lstrip('.'),
                'size':     os.path.getsize(path),
                'mime':     doc.mime_type,
            }
        finally:
            await client.disconnect()

    return asyncio.run(run())

def _fetch_duck_stickers():
    """Завантажує стікер-пак качечки з Telegram"""
    import asyncio
    from telethon import TelegramClient
    from telethon.tl.functions.messages import GetStickerSetRequest
    from telethon.tl.types import InputStickerSetShortName
    try:
        from config import API_ID, API_HASH, PHONE
    except ImportError:
        return {'error': 'No config'}

    async def run():
        client = TelegramClient('session', API_ID, API_HASH)
        await client.start(phone=lambda: PHONE)
        try:
            # Спробуємо кілька назв паку — потрібно знайти точну назву
            # Качечка що показана на скріншотах — це системний стікер Telegram
            for pack_name in ['HotCherry', 'Kuvarzin', 'DuckF']:
                try:
                    sticker_set = await client(GetStickerSetRequest(
                        stickerset=InputStickerSetShortName(pack_name),
                        hash=0,
                    ))
                    downloaded = 0
                    for doc in sticker_set.documents:
                        path = os.path.join(STICKER_PATH, f"{doc.id}.tgs")
                        if not os.path.exists(path):
                            await client.download_file(doc, path)
                        downloaded += 1
                    return {'pack': pack_name, 'downloaded': downloaded}
                except Exception as e:
                    print(f"Pack {pack_name} not found: {e}")
                    continue
            return {'error': 'No duck pack found — update pack name in _fetch_duck_stickers'}
        finally:
            await client.disconnect()

    return asyncio.run(run())

# ── 5. Batch download avatars ────────────────────────────────────────────────
@app.route('/api/avatars/batch', methods=['POST'])
def batch_download_avatars():
    """
    POST {"user_ids": [111, 222, 333]}
    Завантажує аватари для списку user_ids у фоні.
    """
    data     = request.get_json() or {}
    user_ids = data.get('user_ids', [])
    if not user_ids:
        return jsonify({'success': False, 'error': 'user_ids required'}), 400

    task_id = enqueue(_batch_download_avatars, user_ids)
    return jsonify({'success': True, 'task_id': task_id, 'count': len(user_ids)})

def _batch_download_avatars(user_ids: list):
    import asyncio
    from telethon import TelegramClient
    try:
        from config import API_ID, API_HASH, PHONE
    except ImportError:
        return {'error': 'No config'}

    async def run():
        client = TelegramClient('session', API_ID, API_HASH)
        await client.start(phone=lambda: PHONE)
        downloaded = 0
        try:
            for i, uid in enumerate(user_ids):
                path = os.path.join(AVATARS_PATH, f"{uid}.jpg")
                if os.path.exists(path):
                    continue
                try:
                    await client.download_profile_photo(uid, file=path)
                    downloaded += 1
                except Exception as e:
                    print(f"Avatar {uid}: {e}")
                # Затримка щоб не словити FloodWait
                if i % 10 == 0 and i > 0:
                    await asyncio.sleep(1)
        finally:
            await client.disconnect()
        return {'downloaded': downloaded, 'total': len(user_ids)}

    return asyncio.run(run())

# ── 6. Emoji статус конкретного юзера ────────────────────────────────────────
@app.route('/api/user/<int:user_id>/emoji-status', methods=['GET'])
def get_user_emoji_status(user_id):
    """
    Повертає emoji_status_id юзера з БД.
    Якщо ?fetch=1 — іде в Telegram і завантажує .tgs.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT emoji_status_id FROM users WHERE user_id=?", (user_id,))
            row = cursor.fetchone()
        except:
            row = None

        conn.close()

        emoji_id = row['emoji_status_id'] if row and row['emoji_status_id'] else None
        result = {
            'success':    True,
            'user_id':    user_id,
            'emoji_id':   emoji_id,
            'emoji_url':  f"/media/emoji/{emoji_id}.tgs" if emoji_id else None,
            'downloaded': os.path.exists(os.path.join(EMOJI_PATH, f"{emoji_id}.tgs")) if emoji_id else False,
        }

        if request.args.get('fetch', '0') == '1' and emoji_id:
            task_id = enqueue(_download_emoji_blocking, emoji_id)
            result['task_id'] = task_id

        return jsonify(result)

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ── DEBUG: діагностика БД ────────────────────────────────────────────────────
@app.route('/api/debug/db', methods=['GET'])
def debug_db():
    """Показує реальний стан БД — що є в invite_links і users."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT link, title, usage_count, channel_id FROM invite_links ORDER BY created_date DESC LIMIT 30")
        all_links = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT DISTINCT invite_link, COUNT(*) as cnt FROM users GROUP BY invite_link")
        user_links = [dict(r) for r in cursor.fetchall()]

        cursor.execute("""
            SELECT il.link, il.usage_count,
                   COUNT(DISTINCT u.user_id) as matched_users
            FROM invite_links il
            LEFT JOIN users u ON u.invite_link = il.link
            GROUP BY il.link ORDER BY matched_users DESC LIMIT 20
        """)
        match_check = [dict(r) for r in cursor.fetchall()]

        cursor.execute("PRAGMA table_info(invite_links)")
        il_cols = [r[1] for r in cursor.fetchall()]
        cursor.execute("PRAGMA table_info(users)")
        u_cols  = [r[1] for r in cursor.fetchall()]

        conn.close()
        return jsonify({
            'success': True, 'invite_links': all_links,
            'user_links': user_links, 'match_check': match_check,
            'il_columns': il_cols, 'users_columns': u_cols,
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/debug/fix-channel-ids', methods=['POST'])
def fix_channel_ids():
    """Заповнює channel_id в invite_links для старих записів де він NULL."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("PRAGMA table_info(invite_links)")
        cols = [r[1] for r in cursor.fetchall()]
        if 'channel_id' not in cols:
            conn.close()
            return jsonify({'success': False, 'error': 'channel_id column missing'})

        cursor.execute("SELECT COUNT(*) as cnt FROM invite_links WHERE channel_id IS NULL")
        null_count = cursor.fetchone()['cnt']

        cursor.execute("SELECT id FROM channels WHERE is_creator=1 ORDER BY participants_count DESC LIMIT 1")
        row = cursor.fetchone()
        if not row:
            cursor.execute("SELECT id FROM channels ORDER BY participants_count DESC LIMIT 1")
            row = cursor.fetchone()
        if not row:
            conn.close()
            return jsonify({'success': False, 'error': 'No channels in DB'})

        default_channel_id = row['id']
        cursor.execute("UPDATE invite_links SET channel_id=? WHERE channel_id IS NULL", (default_channel_id,))
        updated = cursor.rowcount
        conn.commit(); conn.close()
        return jsonify({'success': True, 'null_count': null_count,
                        'updated': updated, 'default_channel': default_channel_id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ════════════════════════════════════════════════════════════════════════════
# RUN
# ════════════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    print("Flask API v3.0")
    print(f"http://{FLASK_HOST}:{FLASK_PORT}")
    print()
    print("Ендпоінти:")
    print("  GET  /api/status")
    print("  GET  /api/task/<id>")
    print()
    print("  GET  /api/channel/info?channel_id=&refresh=")
    print("  POST /api/channel/sync-full")
    print()
    print("  GET  /api/users?invite_link=&limit=&include_admins=")
    print("  GET  /api/admins")
    print("  GET  /api/channels")
    print()
    print("  GET  /api/invite-links?channel_id=&mine_only=&only_with_users=")
    print("  PUT  /api/invite-links/<link>/admin")
    print("  GET  /api/invite-links/<link>/members?fetch=")
    print()
    print("  GET  /api/recent-actions?fetch=&hours=&limit=")
    print()
    print("  GET  /api/analytics")
    print("  GET  /api/export")
    print()
    print("  GET  /api/avatars/<filename>")
    print("  GET  /media/avatar/<user_id>")
    print("  GET  /media/emoji/<emoji_id>.tgs")
    print("  GET  /media/sticker/<sticker_id>.tgs")
    print("  GET  /media/stickers/duck?fetch=")
    print("  POST /api/avatars/batch  {user_ids:[...]}")
    print()
    print("  POST /api/sync-telegram")
    print("  POST /api/sync-links")
    print()

    app.run(
        host=FLASK_HOST,
        port=FLASK_PORT,
        debug=FLASK_DEBUG,
        use_reloader=FLASK_USE_RELOADER,
    )