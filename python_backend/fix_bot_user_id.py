# fix_bot_user_id.py - Виправлення BOT_USER_ID та перевірка
import sqlite3
from config import DATABASE_PATH

# Жорстко задаємо правильний ID
CORRECT_BOT_USER_ID = 7676349613

def fix_and_check():
    """Виправлення та перевірка BOT_USER_ID"""
    print(f"🔧 Правильний BOT_USER_ID: {CORRECT_BOT_USER_ID}")
    print(f"🔧 Тип: {type(CORRECT_BOT_USER_ID)}")
    
    # Перевіряємо БД
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    print(f"\n🔍 Перевіряємо посилання в БД...")
    cursor.execute('''
        SELECT link, title, creator_user_id
        FROM invite_links 
        WHERE creator_user_id = ?
        LIMIT 3
    ''', (CORRECT_BOT_USER_ID,))
    
    my_links = cursor.fetchall()
    print(f"✅ Знайдено {len(my_links)} моїх посилань:")
    
    for link, title, creator_id in my_links:
        print(f"  📝 {title}")
        print(f"      🔗 {link[:40]}...")
        print(f"      👤 Creator: {creator_id} == {CORRECT_BOT_USER_ID}? {creator_id == CORRECT_BOT_USER_ID}")
    
    # Перевіряємо всі посилання
    cursor.execute('SELECT COUNT(*) FROM invite_links WHERE creator_user_id = ?', (CORRECT_BOT_USER_ID,))
    total_mine = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM invite_links')
    total_all = cursor.fetchone()[0]
    
    print(f"\n📊 ПІДСУМОК:")
    print(f"   Моїх посилань: {total_mine}")
    print(f"   Всього посилань: {total_all}")
    print(f"   Чужих посилань: {total_all - total_mine}")
    
    conn.close()

if __name__ == "__main__":
    fix_and_check()