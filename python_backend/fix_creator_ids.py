# fix_creator_ids.py - Видалення записів з неправильними creator_id
import sqlite3
from config import DATABASE_PATH

CORRECT_BOT_USER_ID = 7676349613

def fix_creator_ids():
    """Видалення записів з неправильними creator_id"""
    print("🔧 Видалення записів з неправильними creator_id...")
    print(f"✅ Правильний ID: {CORRECT_BOT_USER_ID}")
    
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Показуємо що є в БД
    cursor.execute('SELECT link, title, creator_user_id FROM invite_links ORDER BY creator_user_id')
    all_links = cursor.fetchall()
    
    print(f"\n📝 В БД {len(all_links)} посилань:")
    wrong_ids = []
    correct_ids = []
    
    for link, title, creator_id in all_links:
        if creator_id == CORRECT_BOT_USER_ID:
            status = "✅ ПРАВИЛЬНИЙ"
            correct_ids.append((link, title, creator_id))
        else:
            status = f"❌ НЕПРАВИЛЬНИЙ (ID: {creator_id})"
            wrong_ids.append((link, title, creator_id))
        
        print(f"  {status} {title or 'Без назви'}")
        print(f"    🔗 {link[:35]}...")
    
    print(f"\n📊 СТАТИСТИКА:")
    print(f"  ✅ Правильних: {len(correct_ids)}")
    print(f"  ❌ Неправильних: {len(wrong_ids)}")
    
    if wrong_ids:
        print(f"\n🗑️ ВИДАЛЯЄМО НЕПРАВИЛЬНІ ЗАПИСИ:")
        
        for link, title, creator_id in wrong_ids:
            print(f"  🗑️ Видаляємо: {title or 'Без назви'} (Creator ID: {creator_id})")
            cursor.execute('DELETE FROM invite_links WHERE creator_user_id = ? AND link = ?', (creator_id, link))
        
        deleted_count = cursor.rowcount
        conn.commit()
        
        print(f"\n✅ Видалено {len(wrong_ids)} неправильних записів")
        
        # Перевіряємо результат
        cursor.execute('SELECT COUNT(*) FROM invite_links WHERE creator_user_id = ?', (CORRECT_BOT_USER_ID,))
        remaining_count = cursor.fetchone()[0]
        
        print(f"📊 ПІСЛЯ ОЧИЩЕННЯ:")
        print(f"  ✅ Залишилось правильних: {remaining_count}")
        
        if remaining_count > 0:
            cursor.execute('SELECT link, title FROM invite_links WHERE creator_user_id = ?', (CORRECT_BOT_USER_ID,))
            remaining_links = cursor.fetchall()
            
            print(f"\n✅ ЗАЛИШИЛИСЬ ПРАВИЛЬНІ ПОСИЛАННЯ:")
            for link, title in remaining_links:
                print(f"  📝 {title or 'Без назви'}")
                print(f"    🔗 {link[:40]}...")
    else:
        print(f"\n✅ Всі записи мають правильний creator_id!")
    
    conn.close()

if __name__ == "__main__":
    fix_creator_ids()