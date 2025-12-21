# fix_database_structure.py - Міграція БД для роздільного зберігання по каналах
import sqlite3
from config import DATABASE_PATH

def upgrade_database():
    """Оновлення структури БД для роздільного зберігання"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # 1. Додаємо channel_id до invite_links
    cursor.execute("PRAGMA table_info(invite_links)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if 'channel_id' not in columns:
        cursor.execute('ALTER TABLE invite_links ADD COLUMN channel_id INTEGER')
        print("✅ Додано channel_id до invite_links")
    
    # 2. Додаємо channel_id до users
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if 'channel_id' not in columns:
        cursor.execute('ALTER TABLE users ADD COLUMN channel_id INTEGER')
        print("✅ Додано channel_id до users")
    
    # 3. Створюємо таблицю каналів
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS channels (
            channel_id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            username TEXT,
            participants_count INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1
        )
    ''')
    print("✅ Таблиця channels створена")
    
    # 4. Створюємо таблицю адмінів по каналах
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS channel_admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            permissions TEXT,
            FOREIGN KEY (channel_id) REFERENCES channels (channel_id),
            FOREIGN KEY (user_id) REFERENCES users (user_id),
            UNIQUE(channel_id, user_id)
        )
    ''')
    print("✅ Таблиця channel_admins створена")
    
    # 5. Видаляємо посилання без назв
    cursor.execute('''
        DELETE FROM invite_links 
        WHERE title IS NULL OR title = '' OR title = 'Без назви'
    ''')
    deleted = cursor.rowcount
    print(f"✅ Видалено {deleted} посилань без назви")
    
    conn.commit()
    conn.close()
    print("✅ Міграція завершена")

if __name__ == "__main__":
    upgrade_database()