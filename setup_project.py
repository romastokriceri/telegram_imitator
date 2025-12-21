#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Автоматична генерація структури проєкту Telegram Channel Analytics
Запуск: python setup_project_fixed.py
"""

import os
import sqlite3
from pathlib import Path

def create_directory_structure():
    """Створення структури папок"""
    directories = [
        'python_backend',
        'python_backend/static',
        'python_backend/static/avatars',
        'flutter_app/lib',
        'flutter_app/lib/models',
        'flutter_app/lib/services',
        'flutter_app/lib/screens',
        'flutter_app/lib/widgets',
        'docs'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✅ Створено папку: {directory}")

def create_python_backend():
    """Створення Python backend файлів"""
    
    # config.py
    config_content = '''# config.py - Конфігурація Telegram API
import os

# Telegram API credentials (отримати на my.telegram.org)
API_ID = os.getenv('TELEGRAM_API_ID', 'YOUR_API_ID')
API_HASH = os.getenv('TELEGRAM_API_HASH', 'YOUR_API_HASH')
PHONE = os.getenv('TELEGRAM_PHONE', '+380XXXXXXXXX')

# Канал для моніторингу
CHANNEL_USERNAME = os.getenv('CHANNEL_USERNAME', '@your_channel')
CHANNEL_ID = None  # Буде автоматично визначено

# Bot token (опціонально)
BOT_TOKEN = os.getenv('BOT_TOKEN', '')

# Database
DATABASE_PATH = 'analytics.db'

# Flask API
FLASK_HOST = '127.0.0.1'
FLASK_PORT = 8000
FLASK_DEBUG = True

# Static files
AVATARS_PATH = 'static/avatars'
'''
    
    # telegram_userbot.py
    userbot_content = '''# telegram_userbot.py - Real-time userbot для моніторингу каналу
import asyncio
import os
import sqlite3
from datetime import datetime
from telethon import TelegramClient, events
from telethon.tl.types import MessageActionChatJoinedByLink, MessageActionChatAddUser
import aiohttp
import aiofiles
from config import *

class TelegramUserbot:
    def __init__(self):
        self.client = TelegramClient('session', API_ID, API_HASH)
        self.channel_entity = None
        self.running = False
        # Ініціалізуємо базу при створенні об'єкта
        self.ensure_database_exists()
        
    def ensure_database_exists(self):
        """Переконуємося що база даних існує"""
        try:
            from database_init import init_database
            init_database()
        except Exception as e:
            print(f"❌ Помилка ініціалізації бази: {e}")
        
    async def start(self):
        """Запуск userbot"""
        print("🚀 Запуск Telegram userbot...")
        
        await self.client.start(phone=PHONE)
        print("✅ Авторизація успішна")
        
        # Отримання каналу
        try:
            self.channel_entity = await self.client.get_entity(CHANNEL_USERNAME)
            print(f"✅ Канал знайдено: {self.channel_entity.title}")
        except Exception as e:
            print(f"❌ Помилка отримання каналу: {e}")
            return
            
        # Реєстрація обробників подій
        self.register_handlers()
        
        self.running = True
        print("📡 Моніторинг розпочато...")
        
        # Тримаємо з'єднання активним
        try:
            await self.client.run_until_disconnected()
        except KeyboardInterrupt:
            await self.stop()
    
    def register_handlers(self):
        """Реєстрація обробників подій"""
        
        @self.client.on(events.ChatAction)
        async def new_member_handler(event):
            if event.chat_id != self.channel_entity.id:
                return
                
            if hasattr(event.action, 'users'):
                # Нові користувачі приєдналися
                for user_id in event.action.users:
                    try:
                        user = await self.client.get_entity(user_id)
                        invite_link = await self.get_invite_link(event)
                        await self.save_user_data(user, invite_link)
                        print(f"👤 Новий користувач: {user.first_name} через {invite_link}")
                    except Exception as e:
                        print(f"❌ Помилка обробки користувача {user_id}: {e}")
    
    async def get_invite_link(self, event):
        """Визначення запрошувального посилання"""
        try:
            # Намагаємося отримати посилання з повідомлення
            if hasattr(event.action, 'inviter_id'):
                return "admin_invite"
            
            # Перевіряємо останні згенеровані посилання
            links = await self.client.get_admin_log(
                self.channel_entity,
                limit=10,
                events_filter=events.AdminLogEventFilter(invite=True)
            )
            
            if links:
                return f"t.me/+{links[0].action.link.link}"
            
            return "unknown_link"
        except:
            return "unknown_link"
    
    async def save_user_data(self, user, invite_link):
        """Збереження даних користувача в базу"""
        try:
            # Ініціалізація бази якщо потрібно
            self.ensure_database_exists()
            
            # Завантаження аватарки
            avatar_path = await self.download_avatar(user)
            
            # Збереження в базу даних
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            # Спершу перевіряємо чи існує користувач
            cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (user.id,))
            exists = cursor.fetchone()
            
            if exists:
                # Оновлюємо існуючого
                cursor.execute(
                    'UPDATE users SET username = ?, first_name = ?, last_name = ?, avatar_path = ?, is_premium = ?, is_bot = ?, invite_link = ? WHERE user_id = ?',
                    (user.username or '', user.first_name or '', user.last_name or '', avatar_path, getattr(user, 'premium', False), user.bot, invite_link, user.id)
                )
            else:
                # Додаємо нового
                cursor.execute(
                    'INSERT INTO users (user_id, username, first_name, last_name, phone, join_date, avatar_path, is_premium, is_bot, invite_link) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                    (user.id, user.username or '', user.first_name or '', user.last_name or '', getattr(user, 'phone', '') or '', datetime.now().isoformat(), avatar_path, getattr(user, 'premium', False), user.bot, invite_link)
                )
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"❌ Помилка збереження користувача {user.id}: {e}")
    
    async def download_avatar(self, user):
        """Завантаження аватарки користувача"""
        try:
            if not user.photo:
                return None
                
            os.makedirs(AVATARS_PATH, exist_ok=True)
            filename = f"{user.id}_{datetime.now().strftime('%Y%m%d')}.jpg"
            filepath = os.path.join(AVATARS_PATH, filename)
            
            await self.client.download_profile_photo(user, filepath)
            return filename
            
        except Exception as e:
            print(f"❌ Помилка завантаження аватарки для {user.id}: {e}")
            return None
    
    async def stop(self):
        """Зупинка userbot"""
        print("🛑 Зупинка userbot...")
        self.running = False
        await self.client.disconnect()

async def main():
    userbot = TelegramUserbot()
    await userbot.start()

if __name__ == "__main__":
    asyncio.run(main())
'''

    # flask_api.py
    api_content = '''# flask_api.py - REST API для Flutter додатку
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import sqlite3
import json
import os
from datetime import datetime
from config import *

app = Flask(__name__)
CORS(app)

def get_db_connection():
    """Отримання з'єднання з базою даних"""
    # Переконуємося що база існує
    if not os.path.exists(DATABASE_PATH):
        from database_init import init_database
        init_database()
    
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/api/users', methods=['GET'])
def get_users():
    """Отримання списку користувачів"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Параметри запиту
        limit = request.args.get('limit', 100, type=int)
        invite_link = request.args.get('invite_link')
        
        # Базовий запит
        query = "SELECT * FROM users ORDER BY join_date DESC"
        params = []
        
        if invite_link:
            query = "SELECT * FROM users WHERE invite_link = ? ORDER BY join_date DESC"
            params = [invite_link]
        
        if limit:
            query += " LIMIT ?"
            params.append(limit)
        
        cursor.execute(query, params)
        users = cursor.fetchall()
        
        # Перетворення в JSON формат
        users_list = []
        for user in users:
            users_list.append({
                'id': user['user_id'],
                'name': f"{user['first_name']} {user['last_name']}".strip(),
                'username': user['username'],
                'joinDate': user['join_date'],
                'avatarPath': user['avatar_path'],
                'isPremium': bool(user['is_premium']),
                'isBot': bool(user['is_bot']),
                'inviteLink': user['invite_link']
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

@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    """Отримання аналітики по посиланнях"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Статистика по посиланнях
        cursor.execute('SELECT invite_link, COUNT(*) as user_count, COUNT(CASE WHEN is_premium = 1 THEN 1 END) as premium_count, COUNT(CASE WHEN is_bot = 1 THEN 1 END) as bot_count FROM users GROUP BY invite_link ORDER BY user_count DESC')
        
        links_stats = cursor.fetchall()
        
        # Загальна статистика
        cursor.execute('SELECT COUNT(*) as total_users, COUNT(CASE WHEN is_premium = 1 THEN 1 END) as premium_users, COUNT(CASE WHEN is_bot = 1 THEN 1 END) as bot_users FROM users')
        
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
    """Віддача аватарів"""
    return send_from_directory(AVATARS_PATH, filename)

@app.route('/api/export', methods=['GET'])
def export_data():
    """Експорт даних"""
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
            'message': f'Експортовано {len(users)} користувачів'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/status', methods=['GET'])
def get_status():
    """Статус системи"""
    return jsonify({
        'success': True,
        'status': 'running',
        'database': os.path.exists(DATABASE_PATH)
    })

if __name__ == '__main__':
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)
'''

    # database_init.py
    db_init_content = '''# database_init.py - Ініціалізація бази даних
import sqlite3
import os
from config import DATABASE_PATH

def init_database():
    """Створення таблиць бази даних"""
    print("🗄️ Ініціалізація бази даних...")
    
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Таблиця користувачів - одна лінія
        cursor.execute('CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT DEFAULT "", first_name TEXT DEFAULT "", last_name TEXT DEFAULT "", phone TEXT DEFAULT "", join_date TEXT NOT NULL, last_seen TEXT DEFAULT "", avatar_path TEXT DEFAULT "", is_premium INTEGER DEFAULT 0, is_bot INTEGER DEFAULT 0, invite_link TEXT DEFAULT "")')
        
        # Таблиця запрошувальних посилань - одна лінія  
        cursor.execute('CREATE TABLE IF NOT EXISTS invite_links (id INTEGER PRIMARY KEY AUTOINCREMENT, link TEXT UNIQUE, title TEXT, expire_date TEXT, usage_limit INTEGER, created_date TEXT, is_active INTEGER DEFAULT 1)')
        
        # Таблиця активності користувачів - одна лінія
        cursor.execute('CREATE TABLE IF NOT EXISTS user_activity (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, activity_type TEXT, timestamp TEXT, details TEXT, FOREIGN KEY (user_id) REFERENCES users (user_id))')
        
        # Індекси для оптимізації
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_join_date ON users (join_date)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_invite_link ON users (invite_link)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_activity_user_id ON user_activity (user_id)')
        
        conn.commit()
        conn.close()
        
        print("✅ База даних ініціалізована")
        
    except Exception as e:
        print(f"❌ Помилка ініціалізації бази даних: {e}")
        raise

if __name__ == "__main__":
    init_database()
'''

    # requirements.txt
    requirements_content = '''telethon==1.34.0
flask==3.0.0
flask-cors==4.0.0
aiohttp==3.9.0
aiofiles==23.2.0
python-telegram-bot==20.7
requests==2.31.0
'''

    # run.py - головний запускач
    run_content = '''#!/usr/bin/env python3
# run.py - Головний запускач системи
import os
import sys
import threading
import time
import subprocess
from database_init import init_database

def check_config():
    """Перевірка конфігурації"""
    from config import API_ID, API_HASH, PHONE, CHANNEL_USERNAME
    
    if API_ID == 'YOUR_API_ID' or API_HASH == 'YOUR_API_HASH':
        print("❌ Помилка: Налаштуйте API_ID та API_HASH в config.py")
        print("   Отримати на: https://my.telegram.org/auth")
        return False
    
    if PHONE == '+380XXXXXXXXX':
        print("❌ Помилка: Налаштуйте PHONE в config.py")
        return False
        
    if CHANNEL_USERNAME == '@your_channel':
        print("❌ Помилка: Налаштуйте CHANNEL_USERNAME в config.py")
        return False
    
    return True

def run_flask_api():
    """Запуск Flask API в окремому потоці"""
    time.sleep(2)  # Затримка для запуску userbot
    os.system('python flask_api.py')

def main():
    """Головна функція"""
    print("🚀 Запуск Telegram Channel Analytics")
    print("=" * 50)
    
    # Перевірка конфігурації
    if not check_config():
        input("Натисніть Enter для виходу...")
        return
    
    try:
        # Ініціалізація бази даних
        init_database()
        
        # Запуск Flask API в окремому потоці
        flask_thread = threading.Thread(target=run_flask_api, daemon=True)
        flask_thread.start()
        
        print("🌐 Flask API запускається на http://127.0.0.1:8000")
        print("📱 Тепер запустіть Flutter додаток")
        print("=" * 50)
        
        # Запуск userbot (основний потік)
        os.system('python telegram_userbot.py')
        
    except KeyboardInterrupt:
        print("\\n🛑 Зупинено користувачем")
    except Exception as e:
        print(f"❌ Критична помилка: {e}")
        input("Натисніть Enter для виходу...")

if __name__ == "__main__":
    main()
'''

    # Створення файлів
    files = {
        'python_backend/config.py': config_content,
        'python_backend/telegram_userbot.py': userbot_content,
        'python_backend/flask_api.py': api_content,
        'python_backend/database_init.py': db_init_content,
        'python_backend/requirements.txt': requirements_content,
        'python_backend/run.py': run_content
    }
    
    for filepath, content in files.items():
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Створено: {filepath}")

def create_flutter_files():
    """Створення Flutter файлів"""
    
    # models/telegram_user.dart
    user_model_content = '''// models/telegram_user.dart
class TelegramUser {
  final int id;
  final String name;
  final String username;
  final String joinDate;
  final String? avatarPath;
  final bool isPremium;
  final bool isBot;
  final String inviteLink;

  TelegramUser({
    required this.id,
    required this.name,
    required this.username,
    required this.joinDate,
    this.avatarPath,
    required this.isPremium,
    required this.isBot,
    required this.inviteLink,
  });

  factory TelegramUser.fromJson(Map<String, dynamic> json) {
    return TelegramUser(
      id: json['id'],
      name: json['name'] ?? '',
      username: json['username'] ?? '',
      joinDate: json['joinDate'] ?? '',
      avatarPath: json['avatarPath'],
      isPremium: json['isPremium'] ?? false,
      isBot: json['isBot'] ?? false,
      inviteLink: json['inviteLink'] ?? '',
    );
  }

  String get displayName {
    if (name.isNotEmpty) return name;
    if (username.isNotEmpty) return '@$username';
    return 'User $id';
  }

  String get avatarUrl {
    if (avatarPath != null && avatarPath!.isNotEmpty) {
      return 'http://127.0.0.1:8000/api/avatars/$avatarPath';
    }
    return '';
  }

  String get initials {
    if (name.isEmpty) return '?';
    List<String> parts = name.split(' ');
    if (parts.length >= 2) {
      return (parts[0][0] + parts[1][0]).toUpperCase();
    }
    return name[0].toUpperCase();
  }
}
'''

    # services/telegram_service.dart
    service_content = '''// services/telegram_service.dart
import 'dart:convert';
import 'package:http/http.dart' as http;
import '../models/telegram_user.dart';

class TelegramService {
  static const String baseUrl = 'http://127.0.0.1:8000/api';

  static Future<List<TelegramUser>> getChannelUsers({int limit = 100}) async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/users?limit=$limit'),
        headers: {'Content-Type': 'application/json'},
      );

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        if (data['success']) {
          List<dynamic> usersJson = data['users'];
          return usersJson.map((json) => TelegramUser.fromJson(json)).toList();
        }
      }
      throw Exception('Помилка завантаження користувачів');
    } catch (e) {
      print('Помилка TelegramService.getChannelUsers: $e');
      return [];
    }
  }

  static Future<Map<String, dynamic>> getAnalytics() async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/analytics'),
        headers: {'Content-Type': 'application/json'},
      );

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        if (data['success']) {
          return data;
        }
      }
      throw Exception('Помилка завантаження аналітики');
    } catch (e) {
      print('Помилка TelegramService.getAnalytics: $e');
      return {};
    }
  }

  static Future<bool> checkConnection() async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/status'),
        headers: {'Content-Type': 'application/json'},
      );
      return response.statusCode == 200;
    } catch (e) {
      return false;
    }
  }

  static Future<String> exportData() async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/export'),
        headers: {'Content-Type': 'application/json'},
      );

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        if (data['success']) {
          return data['message'];
        }
      }
      throw Exception('Помилка експорту');
    } catch (e) {
      return 'Помилка: $e';
    }
  }
}
'''

    # screens/main_screen.dart
    main_screen_content = '''// screens/main_screen.dart
import 'package:flutter/material.dart';
import '../models/telegram_user.dart';
import '../services/telegram_service.dart';
import '../widgets/user_list_item.dart';

class MainScreen extends StatefulWidget {
  @override
  _MainScreenState createState() => _MainScreenState();
}

class _MainScreenState extends State<MainScreen> {
  List<TelegramUser> users = [];
  bool isLoading = true;
  String? errorMessage;

  @override
  void initState() {
    super.initState();
    loadUsers();
  }

  Future<void> loadUsers() async {
    setState(() {
      isLoading = true;
      errorMessage = null;
    });

    try {
      final loadedUsers = await TelegramService.getChannelUsers();
      setState(() {
        users = loadedUsers;
        isLoading = false;
      });
    } catch (e) {
      setState(() {
        errorMessage = e.toString();
        isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Color(0xFF000000),
      appBar: AppBar(
        backgroundColor: Color(0xFF000000),
        title: Text(
          'Telegram Analytics',
          style: TextStyle(color: Colors.white, fontWeight: FontWeight.w600),
        ),
        actions: [
          IconButton(
            icon: Icon(Icons.refresh, color: Color(0xFF007AFF)),
            onPressed: loadUsers,
          ),
        ],
      ),
      body: _buildBody(),
    );
  }

  Widget _buildBody() {
    if (isLoading) {
      return Center(
        child: CircularProgressIndicator(color: Color(0xFF007AFF)),
      );
    }

    if (errorMessage != null) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.error_outline, color: Colors.red, size: 64),
            SizedBox(height: 16),
            Text(
              'Помилка підключення',
              style: TextStyle(color: Colors.white, fontSize: 18),
            ),
            SizedBox(height: 8),
            Text(
              'Перевірте, чи запущений Python backend',
              style: TextStyle(color: Color(0xFF8E8E93), fontSize: 14),
            ),
            SizedBox(height: 16),
            ElevatedButton(
              onPressed: loadUsers,
              child: Text('Спробувати знову'),
              style: ElevatedButton.styleFrom(
                backgroundColor: Color(0xFF007AFF),
              ),
            ),
          ],
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: loadUsers,
      color: Color(0xFF007AFF),
      child: Column(
        children: [
          _buildHeader(),
          Expanded(
            child: ListView.builder(
              padding: EdgeInsets.symmetric(horizontal: 16),
              itemCount: users.length,
              itemBuilder: (context, index) {
                return UserListItem(user: users[index]);
              },
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildHeader() {
    return Container(
      width: double.infinity,
      padding: EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      color: Color(0xFF1C1C1E),
      child: Text(
        '${users.length} КОРИСТУВАЧІВ',
        style: TextStyle(
          color: Color(0xFF8E8E93),
          fontSize: 13,
          fontWeight: FontWeight.w400,
          letterSpacing: 0.8,
        ),
      ),
    );
  }
}
'''

    # widgets/user_list_item.dart
    user_item_content = '''// widgets/user_list_item.dart
import 'package:flutter/material.dart';
import 'package:cached_network_image/cached_network_image.dart';
import '../models/telegram_user.dart';

class UserListItem extends StatelessWidget {
  final TelegramUser user;

  const UserListItem({Key? key, required this.user}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: EdgeInsets.symmetric(vertical: 12),
      child: Row(
        children: [
          _buildAvatar(),
          SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        user.displayName,
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 17,
                          fontWeight: FontWeight.w400,
                        ),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                    if (user.isPremium)
                      Container(
                        margin: EdgeInsets.only(left: 8),
                        child: Icon(
                          Icons.star,
                          color: Color(0xFFFFD700),
                          size: 16,
                        ),
                      ),
                    if (user.isBot)
                      Container(
                        margin: EdgeInsets.only(left: 8),
                        padding: EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: Color(0xFF007AFF),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Text(
                          'BOT',
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: 10,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                  ],
                ),
                SizedBox(height: 2),
                Text(
                  _formatJoinDate(user.joinDate),
                  style: TextStyle(
                    color: Color(0xFF8E8E93),
                    fontSize: 15,
                    fontWeight: FontWeight.w400,
                  ),
                ),
                if (user.inviteLink.isNotEmpty && user.inviteLink != 'unknown_link')
                  Text(
                    'Через: ${user.inviteLink}',
                    style: TextStyle(
                      color: Color(0xFF007AFF),
                      fontSize: 13,
                      fontWeight: FontWeight.w400,
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildAvatar() {
    if (user.avatarUrl.isNotEmpty) {
      return ClipRRect(
        borderRadius: BorderRadius.circular(25),
        child: CachedNetworkImage(
          imageUrl: user.avatarUrl,
          width: 50,
          height: 50,
          fit: BoxFit.cover,
          placeholder: (context, url) => _buildInitialsAvatar(),
          errorWidget: (context, url, error) => _buildInitialsAvatar(),
        ),
      );
    }
    return _buildInitialsAvatar();
  }

  Widget _buildInitialsAvatar() {
    return CircleAvatar(
      radius: 25,
      backgroundColor: _getAvatarColor(),
      child: Text(
        user.initials,
        style: TextStyle(
          color: Colors.white,
          fontSize: 16,
          fontWeight: FontWeight.w500,
        ),
      ),
    );
  }

  Color _getAvatarColor() {
    final colors = [
      Color(0xFF5BA0F2), Color(0xFF4CD964), Color(0xFFFF3B30),
      Color(0xFFFF9500), Color(0xFFFFCC00), Color(0xFF007AFF),
      Color(0xFF5856D6), Color(0xFFAF52DE), Color(0xFFFF2D92),
      Color(0xFF00C7BE), Color(0xFF34C759), Color(0xFF8E8E93),
    ];
    return colors[user.id % colors.length];
  }

  String _formatJoinDate(String joinDate) {
    try {
      DateTime date = DateTime.parse(joinDate);
      return '${date.day}.${date.month.toString().padLeft(2, '0')}.${date.year} в ${date.hour.toString().padLeft(2, '0')}:${date.minute.toString().padLeft(2, '0')}';
    } catch (e) {
      return joinDate;
    }
  }
}
'''

    # pubspec.yaml
    pubspec_content = '''name: telegram_analytics
description: Telegram Channel Analytics Flutter App

version: 1.0.0+1

environment:
  sdk: '>=3.0.0 <4.0.0'

dependencies:
  flutter:
    sdk: flutter
  http: ^1.1.0
  cached_network_image: ^3.3.0

dev_dependencies:
  flutter_test:
    sdk: flutter

flutter:
  uses-material-design: true
'''

    # main.dart (оновлений)
    main_dart_content = '''import 'package:flutter/material.dart';
import 'screens/main_screen.dart';

void main() {
  runApp(TelegramAnalyticsApp());
}

class TelegramAnalyticsApp extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Telegram Analytics',
      theme: ThemeData.dark().copyWith(
        primaryColor: Color(0xFF007AFF),
        scaffoldBackgroundColor: Color(0xFF000000),
        appBarTheme: AppBarTheme(
          backgroundColor: Color(0xFF000000),
          elevation: 0,
        ),
      ),
      home: MainScreen(),
      debugShowCheckedModeBanner: false,
    );
  }
}
'''

    # Створення Flutter файлів
    flutter_files = {
        'flutter_app/lib/models/telegram_user.dart': user_model_content,
        'flutter_app/lib/services/telegram_service.dart': service_content,
        'flutter_app/lib/screens/main_screen.dart': main_screen_content,
        'flutter_app/lib/widgets/user_list_item.dart': user_item_content,
        'flutter_app/pubspec.yaml': pubspec_content,
        'flutter_app/lib/main.dart': main_dart_content,
    }
    
    for filepath, content in flutter_files.items():
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Створено: {filepath}")

def create_documentation():
    """Створення документації"""
    
    readme_content = '''# Telegram Channel Analytics

Система для моніторингу та аналітики Telegram каналів з відслідковуванням запрошувальних посилань.

## 🚀 Швидкий старт

### 1. Налаштування Python Backend
```bash
cd python_backend
pip install -r requirements.txt
```

### 2. Конфігурація
Відредагуйте `python_backend/config.py`:
- `API_ID` та `API_HASH` - отримати на https://my.telegram.org
- `PHONE` - ваш номер телефону
- `CHANNEL_USERNAME` - ваш канал (@example_channel)

### 3. Запуск
```bash
cd python_backend
python run.py
```

### 4. Flutter додаток
```bash
cd flutter_app
flutter pub get
flutter run
```

## 📱 Функції
- ✅ Real-time моніторинг нових підписників
- ✅ Відслідковування запрошувальних посилань
- ✅ Завантаження аватарок
- ✅ REST API для Flutter
- ✅ SQLite база даних
- ✅ Експорт аналітики

## 🔧 Структура проєкту
```
├── python_backend/          # Python userbot + API
│   ├── config.py           # Конфігурація
│   ├── telegram_userbot.py # Real-time моніторинг
│   ├── flask_api.py        # REST API
│   ├── database_init.py    # База даних
│   └── run.py             # Запуск системи
└── flutter_app/           # Flutter UI
    ├── lib/models/        # Моделі даних
    ├── lib/services/      # HTTP сервіси
    ├── lib/screens/       # Екрани
    └── lib/widgets/       # Віджети
```
'''
    
    setup_guide_content = '''# Інструкція налаштування

## 1. Отримання Telegram API ключів

1. Перейдіть на https://my.telegram.org/auth
2. Увійдіть з вашим номером телефону
3. Перейдіть в "API development tools"
4. Створіть додаток та отримайте:
   - `api_id` (число)
   - `api_hash` (строка)

## 2. Налаштування config.py

```python
API_ID = 1234567  # ваш api_id
API_HASH = 'abcdef123456...'  # ваш api_hash
PHONE = '+380501234567'  # ваш номер
CHANNEL_USERNAME = '@your_channel'  # ваш канал
```

## 3. Перший запуск

При першому запуску `telegram_userbot.py` попросить код підтвердження з Telegram.

## 4. Права доступу

Переконайтеся що ваш акаунт має доступ до каналу як адмін або учасник.

## 5. Troubleshooting

**Помилка авторизації:** Перевірте API_ID, API_HASH та PHONE
**Канал не знайдено:** Перевірте CHANNEL_USERNAME
**Flask не запускається:** Порт 8000 можливо зайнятий
'''

    with open('README.md', 'w', encoding='utf-8') as f:
        f.write(readme_content)
    
    with open('docs/SETUP.md', 'w', encoding='utf-8') as f:
        f.write(setup_guide_content)
    
    print("✅ Створено документацію")

def main():
    """Головна функція автогенерації проєкту"""
    print("🔧 Автогенерація Telegram Channel Analytics проєкту")
    print("=" * 60)
    
    # Створення структури папок
    create_directory_structure()
    print()
    
    # Створення Python backend
    create_python_backend()
    print()
    
    # Створення Flutter файлів
    create_flutter_files()
    print()
    
    # Створення документації
    create_documentation()
    print()
    
    print("🎉 Проєкт успішно згенеровано!")
    print("=" * 60)
    print("📋 Наступні кроки:")
    print("1. cd python_backend && pip install -r requirements.txt")
    print("2. Відредагуйте python_backend/config.py")
    print("3. python python_backend/run.py")
    print("4. cd flutter_app && flutter pub get && flutter run")
    print("=" * 60)

if __name__ == "__main__":
    main()