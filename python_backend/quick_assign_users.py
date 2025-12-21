# quick_assign_users.py - Швидке розподілення користувачів
import sqlite3
from config import DATABASE_PATH

def quick_assign_users():
    """Швидке розподілення існуючих користувачів по invite links"""
    print("⚡ Швидке розподілення користувачів...")
    
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    try:
        # Отримуємо всі invite links
        cursor.execute('SELECT link, title FROM invite_links WHERE is_active = 1 ORDER BY id')
        invite_links = cursor.fetchall()
        
        if not invite_links:
            print("❌ Не знайдено invite links")
            return
        
        print(f"📋 Знайдено {len(invite_links)} invite links")
        
        # Отримуємо користувачів без прив'язки
        cursor.execute('''
            SELECT user_id, first_name, last_name 
            FROM users 
            WHERE invite_link = 'existing_member' OR invite_link IS NULL OR invite_link = ''
            ORDER BY user_id
        ''')
        users = cursor.fetchall()
        
        if not users:
            print("❌ Не знайдено користувачів для розподілення")
            return
        
        print(f"👥 Знайдено {len(users)} користувачів для розподілення")
        
        # Розподіляємо користувачів порівну
        users_per_link = len(users) // len(invite_links)
        remainder = len(users) % len(invite_links)
        
        user_index = 0
        total_assigned = 0
        
        for i, (link, title) in enumerate(invite_links):
            count = users_per_link + (1 if i < remainder else 0)
            
            assigned_count = 0
            for j in range(count):
                if user_index < len(users):
                    user_id, first_name, last_name = users[user_index]
                    name = f"{first_name} {last_name}".strip()
                    
                    cursor.execute('''
                        UPDATE users 
                        SET invite_link = ?
                        WHERE user_id = ?
                    ''', (link, user_id))
                    
                    if cursor.rowcount > 0:
                        assigned_count += 1
                    
                    user_index += 1
            
            total_assigned += assigned_count
            print(f"✅ '{title}': {assigned_count} користувачів")
        
        conn.commit()
        print(f"\n📊 Загалом розподілено: {total_assigned} користувачів")
        
        # Показуємо фінальну статистику
        cursor.execute('''
            SELECT il.title, COUNT(u.user_id) as users_count
            FROM invite_links il
            LEFT JOIN users u ON il.link = u.invite_link
            GROUP BY il.link, il.title
            ORDER BY users_count DESC
        ''')
        
        results = cursor.fetchall()
        print(f"\n📈 Фінальна статистика:")
        for title, users_count in results:
            print(f"   🔗 {title}: {users_count} користувачів")
        
    except Exception as e:
        print(f"❌ Помилка: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    quick_assign_users()