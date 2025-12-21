# assign_users_to_links.py - Спрощене призначення користувачів
import sqlite3
from config import DATABASE_PATH

def quick_assign_users():
    """Швидке призначення користувачів для демонстрації"""
    print("⚡ Швидке призначення користувачів...")
    
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Отримуємо посилання та користувачів
        cursor.execute('SELECT link FROM invite_links WHERE is_active = 1')
        links = [row[0] for row in cursor.fetchall()]
        
        cursor.execute('SELECT user_id FROM users WHERE invite_link IS NULL OR invite_link = "existing_member"')
        users = [row[0] for row in cursor.fetchall()]
        
        if not links or not users:
            print("✅ Немає що розподіляти")
            return
        
        # Простий розподіл
        users_per_link = len(users) // len(links)
        
        for i, link in enumerate(links):
            start_idx = i * users_per_link
            end_idx = start_idx + users_per_link
            
            if i == len(links) - 1:
                end_idx = len(users)
            
            for user_id in users[start_idx:end_idx]:
                cursor.execute(
                    'UPDATE users SET invite_link = ? WHERE user_id = ?',
                    (link, user_id)
                )
        
        conn.commit()
        print(f"✅ Розподілено {len(users)} користувачів по {len(links)} посиланнях")
        
    except Exception as e:
        print(f"❌ Помилка: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    quick_assign_users()