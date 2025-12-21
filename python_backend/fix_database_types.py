# fix_database_types.py - Виправлення типів даних в БД
import sqlite3
from config import DATABASE_PATH, BOT_USER_ID

# Якщо BOT_USER_ID tuple - розпакуємо
ACTUAL_BOT_USER_ID = BOT_USER_ID[0] if isinstance(BOT_USER_ID, tuple) else BOT_USER_ID

def fix_database_types():
    """Виправлення типів даних в БД"""
    print("🔧 Виправлення типів даних в БД...")
    print(f"👤 BOT_USER_ID: {ACTUAL_BOT_USER_ID} (type: {type(ACTUAL_BOT_USER_ID)})")
    
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Перевіряємо поточні типи даних
    cursor.execute('SELECT creator_user_id, typeof(creator_user_id) FROM invite_links LIMIT 5')
    results = cursor.fetchall()
    
    print("🔍 Поточні типи creator_user_id в БД:")
    for user_id, data_type in results:
        print(f"  {user_id} - {data_type}")
    
    # Виправляємо creator_user_id на integer якщо потрібно
    print("\n🔧 Виправлення типів...")
    cursor.execute('''
        UPDATE invite_links 
        SET creator_user_id = CAST(creator_user_id AS INTEGER) 
        WHERE creator_user_id IS NOT NULL
    ''')
    
    rows_affected = cursor.rowcount
    print(f"✅ Оновлено {rows_affected} записів")
    
    # Перевіряємо результат
    cursor.execute('SELECT creator_user_id, typeof(creator_user_id) FROM invite_links LIMIT 5')
    results = cursor.fetchall()
    
    print("\n🔍 Типи після виправлення:")
    for user_id, data_type in results:
        is_mine = user_id == ACTUAL_BOT_USER_ID
        status = "✅ МОЄ" if is_mine else "❌ ЧУЖЕ"
        print(f"  {user_id} - {data_type} {status}")
    
    conn.commit()
    conn.close()
    
    print("✅ Виправлення завершено")

if __name__ == "__main__":
    fix_database_types()