# simple_new_link_test.py - Простий тест створення нового посилання
import requests
import sqlite3
from datetime import datetime
from config import DATABASE_PATH

def test_current_workflow():
    """Тест поточного workflow без створення нових посилань"""
    print("🧪 ТЕСТ: Поточний workflow системи")
    print("="*50)
    
    # 1. Поточний стан БД
    print("\n📊 КРОК 1: Поточний стан БД")
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM invite_links WHERE creator_user_id = 7676349613')
    current_count = cursor.fetchone()[0]
    
    cursor.execute('''
        SELECT title, link, usage_count 
        FROM invite_links 
        WHERE creator_user_id = 7676349613 
        ORDER BY created_date DESC 
        LIMIT 3
    ''')
    recent_links = cursor.fetchall()
    
    print(f"  📝 Всього моїх посилань: {current_count}")
    print(f"  🔗 Останні 3 посилання:")
    for title, link, usage in recent_links:
        print(f"    • {title or 'Без назви'} - {usage} використань")
        print(f"      {link[:40]}...")
    
    conn.close()
    
    # 2. Тест API синхронізації (якщо Flask запущений)
    print(f"\n🔄 КРОК 2: Тест API синхронізації")
    try:
        response = requests.post('http://127.0.0.1:8000/api/sync', timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                print(f"  ✅ API синхронізація успішна")
            else:
                print(f"  ❌ API помилка: {data.get('error', 'Unknown')}")
        else:
            print(f"  ❌ HTTP помилка: {response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print(f"  ⚠️  Flask API не запущений")
        print(f"     Запусти: python flask_api.py")
    except Exception as e:
        print(f"  ❌ Помилка API: {e}")
    
    # 3. Перевірка після синхронізації
    print(f"\n📊 КРОК 3: Стан БД після синхронізації")
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM invite_links WHERE creator_user_id = 7676349613')
    after_count = cursor.fetchone()[0]
    
    conn.close()
    
    print(f"  📝 Всього моїх посилань: {after_count}")
    
    if after_count == current_count:
        print(f"  ✅ Кількість не змінилась - це нормально")
    else:
        print(f"  📈 Додалось: {after_count - current_count} посилань")
    
    # 4. Рекомендації
    print(f"\n" + "="*50)
    print(f"💡 ЯК ПРАЦЮЄ СИСТЕМА:")
    print(f"")
    print(f"📱 У TELEGRAM:")
    print(f"  1. Створи нове посилання в будь-якому з каналів:")
    print(f"     • Kirill Volkov | TRADE")
    print(f"     • ALT.KOД [Vladimyr] ") 
    print(f"     • Test Analytics")
    print(f"  2. Дай йому назву (наприклад 'Flutter Test 2')")
    print(f"")
    print(f"🔄 СИНХРОНІЗАЦІЯ:")
    print(f"  3. У Flask API: POST /api/sync")
    print(f"  4. Або ручно: python clean_sync.py")
    print(f"")
    print(f"📱 У FLUTTER:")
    print(f"  5. Pull-to-refresh автоматично викликає синхронізацію")
    print(f"  6. Нове посилання з'явиться в списку")
    print(f"")
    print(f"▶️  НАСТУПНІ КРОКИ:")
    print(f"  1. Запусти Flask API: python flask_api.py")
    print(f"  2. Запусти Flutter: flutter run")
    print(f"  3. Створи нове посилання в Telegram")
    print(f"  4. Зроби pull-to-refresh в Flutter")
    
    return current_count

if __name__ == "__main__":
    count = test_current_workflow()