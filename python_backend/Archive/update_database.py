# update_database.py - Оновлення структури БД для каналів та invite links
import sqlite3
import os
from config import DATABASE_PATH

def update_database():
    """Оновлення структури бази даних"""
    print("🔄 Оновлення структури бази даних...")
    
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # ПОВНІСТЮ ВИДАЛЯЄМО старі таблиці
    print("  🗑️ Видаляємо старі таблиці...")
    cursor.execute("DROP TABLE IF EXISTS invite_links")
    cursor.execute("DROP TABLE IF EXISTS channels") 
    cursor.execute("DROP TABLE IF EXISTS users")
    print("  ✅ Старі таблиці видалені")
    
    # Таблиця каналів
    cursor.execute('''
        CREATE TABLE channels (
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
    
    # Оновлена таблиця invite_links
    cursor.execute('''
        CREATE TABLE invite_links (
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
    
    # Оновлюємо users таблицю якщо потрібно
    cursor.execute('''
        CREATE TABLE users (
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
    
    print("✅ База даних ПОВНІСТЮ очищена та пересторена!")

if __name__ == "__main__":
    update_database()