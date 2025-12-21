# fix_config_issue.py - Виправлення проблеми з BOT_USER_ID
import sqlite3
from config import DATABASE_PATH

# ЖОРСТКО ЗАДАЄМО ПРАВИЛЬНИЙ ID
CORRECT_BOT_USER_ID = 7676349613

def fix_user_id_issue():
    """Виправлення проблеми з типами BOT_USER_ID"""
    
    print(f"🔧 Виправляємо проблему з BOT_USER_ID...")
    print(f"✅ Правильний ID: {CORRECT_BOT_USER_ID} (type: {type(CORRECT_BOT_USER_ID)})")
    
    # Імпортуємо з config і показуємо проблему
    try:
        from config import BOT_USER_ID
        print(f"❌ BOT_USER_ID з config: {BOT_USER_ID} (type: {type(BOT_USER_ID)})")
        
        if isinstance(BOT_USER_ID, tuple):
            print(f"⚠️ BOT_USER_ID є tuple - це проблема!")
            actual_id = BOT_USER_ID[0]
        else:
            actual_id = BOT_USER_ID
            
        print(f"🔧 Використовуємо: {actual_id}")
        
    except Exception as e:
        print(f"❌ Помилка імпорту config: {e}")
        actual_id = CORRECT_BOT_USER_ID
    
    # Перевіряємо БД з правильним ID
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    print(f"\n🔍 Перевіряємо БД з ID {CORRECT_BOT_USER_ID}:")
    
    cursor.execute('''
        SELECT link, title, creator_user_id, typeof(creator_user_id)
        FROM invite_links 
        WHERE creator_user_id = ?
    ''', (CORRECT_BOT_USER_ID,))
    
    my_links = cursor.fetchall()
    print(f"✅ Знайдено {len(my_links)} посилань з правильним ID:")
    
    for link, title, creator_id, id_type in my_links:
        print(f"  📝 {title}")
        print(f"      🔗 {link[:40]}...")
        print(f"      👤 Creator: {creator_id} ({id_type})")
        print()
    
    # Статистика
    cursor.execute('SELECT COUNT(*) FROM invite_links WHERE creator_user_id = ?', (CORRECT_BOT_USER_ID,))
    my_count = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM invite_links')
    total_count = cursor.fetchone()[0]
    
    print(f"📊 РЕЗУЛЬТАТ:")
    print(f"  ✅ Моїх посилань: {my_count}")
    print(f"  📝 Всього в БД: {total_count}")
    print(f"  ❌ Чужих: {total_count - my_count}")
    
    conn.close()
    
    return my_count > 0

if __name__ == "__main__":
    if fix_user_id_issue():
        print(f"\n🎯 ПРОБЛЕМА: BOT_USER_ID читається як tuple")
        print(f"🔧 РІШЕННЯ: Виправити check_sync_results.py")
    else:
        print(f"\n❌ Проблема глибша - посилання не знайдені в БД")