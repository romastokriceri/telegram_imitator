# flask_api.py - REST API with admin support
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import sqlite3
import json
import os
from datetime import datetime

# Import config with fallback
try:
    from config import *
    # ГђВЇГђВєГ‘вЂ°ГђВѕ BOT_USER_ID tuple - Г‘в‚¬ГђВѕГђВ·ГђВїГђВ°ГђВєГ‘Ж’Г‘вЂќГђВјГђВѕ
    ACTUAL_BOT_USER_ID = BOT_USER_ID[0] if isinstance(BOT_USER_ID, tuple) else BOT_USER_ID
except ImportError:
    # Fallback config if config.py doesn't exist
    DATABASE_PATH = 'analytics.db'
    FLASK_HOST = 'http://127.0.0.1:4040'
    FLASK_PORT = 8000
    FLASK_DEBUG = False
    FLASK_USE_RELOADER = False
    AVATARS_PATH = 'static/avatars'
    ACTUAL_BOT_USER_ID = 7676349613  # Fallback

app = Flask(__name__)
CORS(app)

def get_db_connection():
    """Get database connection"""
    if not os.path.exists(DATABASE_PATH):
        try:
            from database_migration import migrate_database
            migrate_database()
        except ImportError:
            # Create basic tables if migration doesn't exist
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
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
                    is_admin INTEGER DEFAULT 0
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS invite_links (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    link TEXT UNIQUE,
                    title TEXT,
                    expire_date TEXT,
                    usage_limit INTEGER,
                    created_date TEXT,
                    is_active INTEGER DEFAULT 1,
                    creator_user_id INTEGER
                )
            ''')
            seed_test_admins = os.getenv("SEED_TEST_ADMINS", "0").strip().lower() in ("1", "true", "yes", "on")
            if seed_test_admins:
                test_admins = [
                    (1, 'admin1', 'Lyubov', '', '', '2025-07-04 03:16', '', '', 0, 0, '', 1),
                    (2, 'admin2', 'Sergey', 'Nikolaevich', '', '2025-07-05 10:30', '', '', 0, 0, '', 1),
                    (3, 'admin3', 'Elena', '', '', '2025-07-06 15:45', '', '', 0, 0, '', 1)
                ]
                for admin in test_admins:
                    cursor.execute('''
                        INSERT OR REPLACE INTO users 
                        (user_id, username, first_name, last_name, phone, join_date, 
                         last_seen, avatar_path, is_premium, is_bot, invite_link, is_admin)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', admin)
            conn.commit()
            conn.close()
    
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_current_bot_user_id():
    """Resolve current account id used for invite-links filtering."""
    try:
        if os.path.exists('bot_user_id.txt'):
            with open('bot_user_id.txt', 'r', encoding='utf-8') as f:
                value = f.read().strip()
                if value:
                    return int(value)
    except Exception:
        pass

    try:
        return int(ACTUAL_BOT_USER_ID)
    except Exception:
        return None

# Р’ flask_api.py РґРѕРґР°Р№ endpoint:
@app.route('/api/sync-telegram', methods=['POST'])
def sync_telegram():
    try:
        from telegram_sync import sync_data_blocking
        sync_data_blocking()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/users', methods=['GET'])
def get_users():
    """Get users list"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        limit = request.args.get('limit', 100, type=int)
        invite_link = request.args.get('invite_link')
        channel_id = request.args.get('channel_id', type=int)
        include_admins = str(request.args.get('include_admins', '0')).strip().lower() in ('1', 'true', 'yes', 'on')

        query = "SELECT * FROM users"
        params = []
        filters = []

        if invite_link:
            filters.append("invite_link = ?")
            params.append(invite_link)

        if channel_id is not None:
            filters.append("channel_id = ?")
            params.append(channel_id)

        if not include_admins:
            filters.append("COALESCE(is_admin, 0) = 0")

        if filters:
            query += " WHERE " + " AND ".join(filters)

        query += " ORDER BY join_date DESC"
        
        if limit:
            query += " LIMIT ?"
            params.append(limit)
        
        cursor.execute(query, params)
        users = cursor.fetchall()
        
        users_list = []
        for user in users:
            users_list.append({
                'id': user['user_id'],
                'name': f"{user['first_name'] or ''} {user['last_name'] or ''}".strip(),
                'username': user['username'] or '',
                'joinDate': user['join_date'] or '',
                'lastSeen': user['last_seen'] or '',
                'avatarPath': os.path.basename(user['avatar_path']) if user['avatar_path'] else '',
                'isPremium': bool(user['is_premium']),
                'isBot': bool(user['is_bot']),
                'isAdmin': bool(user['is_admin'] if 'is_admin' in user.keys() else 0),
                'inviteLink': user['invite_link'] or '',
                'channelId': user['channel_id'] if 'channel_id' in user.keys() else None
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'count': len(users_list),
            'users': users_list
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/admins', methods=['GET'])
def get_admins():
    """Get admins list"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE is_admin = 1 ORDER BY first_name")
        admins = cursor.fetchall()
        
        admins_list = []
        for admin in admins:
            admins_list.append({
                'id': admin['user_id'],
                'name': f"{admin['first_name'] or ''} {admin['last_name'] or ''}".strip(),
                'username': admin['username'] or '',
                'avatarPath': os.path.basename(admin['avatar_path']) if admin['avatar_path'] else '',
                'joinDate': admin['join_date']
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'count': len(admins_list),
            'admins': admins_list
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/channels', methods=['GET'])
def get_channels():
    """РћС‚СЂРёРјР°РЅРЅСЏ РєР°РЅР°Р»С–РІ РґРµ Р±РѕС‚ Р°РґРјС–РЅ"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # РџРµСЂРµРІС–СЂСЏС”РјРѕ С‡Рё С–СЃРЅСѓС” С‚Р°Р±Р»РёС†СЏ channels
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='channels'")
        table_exists = cursor.fetchone()
        
        if not table_exists:
            conn.close()
            return jsonify({
                'success': True,
                'channels': []
            })
        
        # РџРµСЂРµРІС–СЂСЏС”РјРѕ СЃС‚СЂСѓРєС‚СѓСЂСѓ С‚Р°Р±Р»РёС†С–
        cursor.execute("PRAGMA table_info(channels)")
        columns = [row[1] for row in cursor.fetchall()]
        
        # Р’РёРєРѕСЂРёСЃС‚РѕРІСѓС”РјРѕ РїСЂР°РІРёР»СЊРЅС– РЅР°Р·РІРё РєРѕР»РѕРЅРѕРє
        if 'title' in columns:
            cursor.execute('SELECT * FROM channels WHERE is_admin = 1 OR is_creator = 1 ORDER BY title')
        else:
            cursor.execute('SELECT * FROM channels ORDER BY id')
            
        channels = cursor.fetchall()
        
        channels_list = []
        for channel in channels:
            # Р’РРџР РђР’Р›Р•РќРќРЇ: РІРёРєРѕСЂРёСЃС‚РѕРІСѓР№ dict() Р·Р°РјС–СЃС‚СЊ .get()
            channel_dict = dict(channel)
            channels_list.append({
                'id': channel_dict['id'],
                'title': channel_dict.get('title', f"Channel {channel_dict['id']}"),
                'username': channel_dict.get('username', ''),
                'participants_count': channel_dict.get('participants_count', 0)
            })
        
        conn.close()
        return jsonify({
            'success': True,
            'channels': channels_list
        })
        
    except Exception as e:
        print(f"Error getting channels: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/invite-links', methods=['GET'])
def get_invite_links():
    """Get invite links with admin info"""
    try:
        bot_id = get_current_bot_user_id()
        channel_id = request.args.get('channel_id', type=int)
        only_with_users = str(request.args.get('only_with_users', '1')).strip().lower() in ('1', 'true', 'yes', 'on')
        mine_only = str(request.args.get('mine_only', '0')).strip().lower() in ('1', 'true', 'yes', 'on')

        conn = get_db_connection()
        cursor = conn.cursor()

        query = '''
            SELECT il.link, il.title, il.usage_count, il.usage_limit,
                   il.created_date, il.is_active, il.expire_date, il.creator_user_id,
                   il.channel_id, ch.title as channel_title,
                   u.first_name as creator_first_name, u.last_name as creator_last_name,
                   u.username as creator_username, u.avatar_path as creator_avatar,
                   COUNT(users.user_id) as users_in_db
            FROM invite_links il
            LEFT JOIN users u ON il.creator_user_id = u.user_id
            LEFT JOIN users users ON il.link = users.invite_link
            LEFT JOIN channels ch ON il.channel_id = ch.id
        '''

        params = []
        filters = []

        if mine_only and bot_id is not None:
            filters.append("il.creator_user_id = ?")
            params.append(bot_id)

        if channel_id is not None:
            filters.append("il.channel_id = ?")
            params.append(channel_id)

        if filters:
            query += " WHERE " + " AND ".join(filters)

        query += '''
            GROUP BY il.link, il.title, il.usage_count, il.usage_limit,
                     il.created_date, il.is_active, il.expire_date, il.creator_user_id,
                     il.channel_id, ch.title,
                     u.first_name, u.last_name, u.username, u.avatar_path
        '''

        if only_with_users:
            query += ' HAVING COUNT(users.user_id) > 0 OR il.usage_count > 0'

        query += ' ORDER BY il.created_date DESC'

        cursor.execute(query, params)

        links = []
        for row in cursor.fetchall():
            creator_name = f"{row['creator_first_name'] or ''} {row['creator_last_name'] or ''}".strip()
            if not creator_name and row['creator_username']:
                creator_name = row['creator_username']

            link = {
                'link': row['link'],
                'title': row['title'],
                'usageCount': row['usage_count'] or 0,
                'usageLimit': row['usage_limit'] or 0,
                'createdDate': row['created_date'],
                'isActive': bool(row['is_active']),
                'expireDate': row['expire_date'],
                'usersInDb': row['users_in_db'],
                'creatorId': row['creator_user_id'],
                'creatorName': creator_name or 'Unknown',
                'creatorUsername': row['creator_username'] or '',
                'creatorAvatar': os.path.basename(row['creator_avatar']) if row['creator_avatar'] else '',
                'channelId': row['channel_id'],
                'channelTitle': row['channel_title'] or ''
            }
            links.append(link)

        conn.close()

        return jsonify({
            'success': True,
            'count': len(links),
            'links': links
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/invite-links/<path:link>/admin', methods=['PUT'])
def update_link_admin(link):
    """Change admin for invite link"""
    try:
        data = request.get_json()
        admin_id = data.get('admin_id')
        
        if not admin_id:
            return jsonify({
                'success': False,
                'error': 'admin_id required'
            }), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if admin exists
        cursor.execute("SELECT user_id FROM users WHERE user_id = ? AND is_admin = 1", (admin_id,))
        if not cursor.fetchone():
            return jsonify({
                'success': False,
                'error': 'Admin not found'
            }), 404
        
        # Update creator_user_id
        cursor.execute(
            "UPDATE invite_links SET creator_user_id = ? WHERE link = ?",
            (admin_id, link)
        )
        
        if cursor.rowcount == 0:
            return jsonify({
                'success': False,
                'error': 'Link not found'
            }), 404
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Admin updated'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    """Get analytics by links"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT invite_link, COUNT(*) as user_count, 
                   COUNT(CASE WHEN is_premium = 1 THEN 1 END) as premium_count, 
                   COUNT(CASE WHEN is_bot = 1 THEN 1 END) as bot_count 
            FROM users 
            GROUP BY invite_link 
            ORDER BY user_count DESC
        ''')
        
        links_stats = cursor.fetchall()
        
        cursor.execute('''
            SELECT COUNT(*) as total_users, 
                   COUNT(CASE WHEN is_premium = 1 THEN 1 END) as premium_users, 
                   COUNT(CASE WHEN is_bot = 1 THEN 1 END) as bot_users 
            FROM users
        ''')
        
        total_stats = cursor.fetchone()
        
        conn.close()
        
        return jsonify({
            'success': True,
            'total_stats': dict(total_stats),
            'links_stats': [dict(row) for row in links_stats]
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/avatars/<filename>')
def serve_avatar(filename):
    """Serve avatars"""
    try:
        return send_from_directory(AVATARS_PATH, filename)
    except Exception as e:
        return jsonify({'error': str(e)}), 404

@app.route('/api/export', methods=['GET'])
def export_data():
    """Export data"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users ORDER BY join_date DESC")
        users = cursor.fetchall()
        
        export_data = {
            'export_date': datetime.now().isoformat(),
            'total_users': len(users),
            'users': [dict(user) for user in users]
        }
        
        filename = f"telegram_analytics_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        
        conn.close()
        
        return jsonify({
            'success': True,
            'filename': filename,
            'message': f'Exported {len(users)} users'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/status', methods=['GET'])
def get_status():
    """System status"""
    return jsonify({
        'success': True,
        'status': 'running',
        'database': os.path.exists(DATABASE_PATH),
        'api_version': '2.0'
    })

if __name__ == '__main__':
    print("Starting Flask API server with admin support...")
    print(f"API available at: http://{FLASK_HOST}:{FLASK_PORT}")
    print("Available endpoints:")
    print("   GET /api/status")
    print("   GET /api/users")
    print("   GET /api/admins")
    print("   GET /api/analytics") 
    print("   GET /api/invite-links")
    print("   PUT /api/invite-links/<link>/admin")
    print("   GET /api/avatars/<filename>")
    print("   GET /api/export")
    
    app.run(
        host=FLASK_HOST,
        port=FLASK_PORT,
        debug=FLASK_DEBUG,
        use_reloader=FLASK_USE_RELOADER
    )

