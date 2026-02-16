# database_migration.py - Database migration for admin support
import sqlite3
import sys
import os
from config import DATABASE_PATH

# database_migration.py - на початку migrate_database() додай:

def migrate_database():
    print("Database migration started...")
    
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # СПОЧАТКУ СТВОРИ ТАБЛИЦІ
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
                is_admin INTEGER DEFAULT 0,
                channel_id INTEGER
            )
        ''')
        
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
                users_in_db INTEGER DEFAULT 0,
                channel_id INTEGER
            )
        ''')
        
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
            
        # Check if creator_user_id column exists
        cursor.execute("PRAGMA table_info(invite_links)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'creator_user_id' not in columns:
            print("Adding creator_user_id field to invite_links...")
            cursor.execute('ALTER TABLE invite_links ADD COLUMN creator_user_id INTEGER')
        
        # Check if is_admin column exists in users
        cursor.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'is_admin' not in columns:
            print("Adding is_admin field to users...")
            cursor.execute('ALTER TABLE users ADD COLUMN is_admin INTEGER DEFAULT 0')
        
        # Optionally seed test admins for local demo only
        cursor.execute("SELECT COUNT(*) FROM users WHERE is_admin = 1")
        admin_count = cursor.fetchone()[0]

        seed_test_admins = os.getenv("SEED_TEST_ADMINS", "0").strip().lower() in ("1", "true", "yes", "on")

        if admin_count == 0 and seed_test_admins:
            print("Adding test admins...")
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
        elif admin_count == 0:
            print("Skipping test admins seeding (SEED_TEST_ADMINS is not enabled)")
        
        conn.commit()
        conn.close()
        print("Migration completed successfully")
        
    except Exception as e:
        print(f"Migration error: {e}")
        raise

if __name__ == "__main__":
    migrate_database()
