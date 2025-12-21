# database_migration.py - Database migration for admin support
import sqlite3
import sys
import os
from config import DATABASE_PATH

def migrate_database():
    """Database migration for admin support"""
    print("Database migration started...")
    
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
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
        
        # Add test admins if table is empty
        cursor.execute("SELECT COUNT(*) FROM users WHERE is_admin = 1")
        admin_count = cursor.fetchone()[0]
        
        if admin_count == 0:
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
        
        conn.commit()
        conn.close()
        print("Migration completed successfully")
        
    except Exception as e:
        print(f"Migration error: {e}")
        raise

if __name__ == "__main__":
    migrate_database()