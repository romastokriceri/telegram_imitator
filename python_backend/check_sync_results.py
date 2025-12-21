# check_sync_results.py - Перевірка результатів синхронізації
import sqlite3
from config import DATABASE_PATH, BOT_USER_ID

def check_sync_results():
    """Перевірка що зберігається в БД після синхронізації"""
    print("🔍 Перевірка результатів синхронізації...")
    print(f"👤 Мій User ID: {BOT_USER_ID}")
    print("-" * 50)
    
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Перевіряємо канали
    print("📢 КАНАЛИ В БД:")
    cursor.execute('SELECT id, title, username, participants_count, is_admin, is_creator FROM channels')
    channels = cursor.fetchall()
    
    if channels:
        for channel in channels:
            status = "👑 CREATOR" if channel[5] else "👮 ADMIN"
            username_str = f"@{channel[2]}" if channel[2] else "Приватний"
            print(f"  {status} {channel[1]}")
            print(f"       {username_str} | ID: {channel[0]} | Учасників: {channel[3]}")
    else:
        print("  ❌ Каналів в БД немає")
    
    print()
    
    # Перевіряємо invite links
    print("🔗 INVITE LINKS В БД:")
    cursor.execute('''
        SELECT il.link, il.title, il.creator_user_id, il.usage_count, 
               il.created_date, c.title as channel_title
        FROM invite_links il
        LEFT JOIN channels c ON il.channel_id = c.id
        ORDER BY il.created_date DESC
    ''')
    links = cursor.fetchall()
    
    if links:
        my_links = 0
        other_links = 0
        
        for link in links:
            is_mine = link[2] == BOT_USER_ID
            status = "✅ МОЄ" if is_mine else "❌ ЧУЖЕ"
            
            if is_mine:
                my_links += 1
            else:
                other_links += 1
                
            print(f"  {status} {link[1]}")
            print(f"       Канал: {link[5]}")
            print(f"       Посилання: {link[0][:40]}...")
            print(f"       Creator ID: {link[2]} | Використань: {link[3]}")
            print(f"       Створено: {link[4]}")
            print()
        
        print(f"📊 ПІДСУМОК: {my_links} моїх посилань, {other_links} чужих")
    else:
        print("  ❌ Посилань в БД немає")
    
    print()
    
    # Перевіряємо користувачів
    print("👥 КОРИСТУВАЧІ В БД:")
    cursor.execute('SELECT COUNT(*) FROM users')
    user_count = cursor.fetchone()[0]
    print(f"  Всього користувачів: {user_count}")
    
    if user_count > 0:
        cursor.execute('''
            SELECT invite_link, COUNT(*) 
            FROM users 
            WHERE invite_link IS NOT NULL AND invite_link != ''
            GROUP BY invite_link
        ''')
        user_links = cursor.fetchall()
        
        print("  За посиланнями:")
        for link, count in user_links:
            print(f"    {link[:30]}... - {count} користувачів")
    
    conn.close()
    print("-" * 50)
    print("✅ Перевірка завершена")

if __name__ == "__main__":
    check_sync_results()