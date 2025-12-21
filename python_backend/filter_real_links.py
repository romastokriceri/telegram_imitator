# filter_real_links.py - Фільтрація реально створених посилань (без Primary links)
import sqlite3
from datetime import datetime
from config import DATABASE_PATH

CORRECT_BOT_USER_ID = 7676349613

def filter_real_links():
    """Відфільтрувати реально створені посилання від Primary links"""
    print("🔍 Фільтрація реально створених посилань...")
    print(f"👤 Мій User ID: {CORRECT_BOT_USER_ID}")
    print("-" * 50)
    
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Отримуємо всі посилання по каналах
    cursor.execute('''
        SELECT il.link, il.title, il.channel_id, il.created_date, il.usage_count,
               c.title as channel_title, il.creator_user_id
        FROM invite_links il
        LEFT JOIN channels c ON il.channel_id = c.id
        WHERE il.creator_user_id = ?
        ORDER BY c.id, il.created_date ASC
    ''', (CORRECT_BOT_USER_ID,))
    
    all_links = cursor.fetchall()
    
    print(f"📝 Всього посилань в БД: {len(all_links)}")
    print("\n📊 АНАЛІЗ ПО КАНАЛАХ:")
    
    real_links = []
    primary_links = []
    current_channel = None
    
    for link_data in all_links:
        link, title, channel_id, created_date, usage_count, channel_title, creator_id = link_data
        
        if current_channel != channel_id:
            if current_channel is not None:
                print()  # Розділювач між каналами
            current_channel = channel_id
            print(f"\n📢 Канал: {channel_title}")
            channel_first_link = True
        else:
            channel_first_link = False
        
        # Логіка визначення Primary link
        is_primary = False
        
        # Критерії Primary link:
        # 1. Перше посилання в каналі
        # 2. Title = None або "Без назви"  
        # 3. Дуже старе (перше створене)
        
        if channel_first_link and (not title or title == "Без назви"):
            is_primary = True
            primary_reason = "Перше посилання + немає назви"
        elif not title or title == "Без назви":
            # Можливо Primary, але не перше - треба перевірити
            if usage_count == 0:
                is_primary = True  
                primary_reason = "Немає назви + не використовується"
            else:
                is_primary = False
                primary_reason = ""
        else:
            is_primary = False
            primary_reason = ""
        
        # Форматуємо дату
        try:
            date_obj = datetime.fromisoformat(created_date.replace('Z', '+00:00').replace('+00:00', ''))
            formatted_date = date_obj.strftime('%Y-%m-%d %H:%M')
        except:
            formatted_date = created_date[:16]
        
        # Показуємо посилання
        if is_primary:
            status = f"🔸 PRIMARY ({primary_reason})"
            primary_links.append(link_data)
        else:
            status = "✅ РЕАЛЬНЕ"
            real_links.append(link_data)
        
        print(f"  {status}")
        print(f"    📝 Назва: {title or 'Без назви'}")
        print(f"    🔗 Посилання: {link[:35]}...")
        print(f"    📅 Створено: {formatted_date}")
        print(f"    👥 Використань: {usage_count}")
        
    print(f"\n" + "="*50)
    print(f"📊 ПІДСУМОК ФІЛЬТРАЦІЇ:")
    print(f"  ✅ Реально створених: {len(real_links)}")
    print(f"  🔸 Primary links: {len(primary_links)}")
    print(f"  📝 Всього: {len(all_links)}")
    
    if len(real_links) == 5:
        print(f"\n🎯 ВІДПОВІДЬ: У тебе дійсно 5 реально створених посилань!")
        print(f"🔸 {len(primary_links)} Primary links створені автоматично Telegram")
    
    conn.close()
    
    # Показуємо які посилання реальні
    if real_links:
        print(f"\n✅ РЕАЛЬНО СТВОРЕНІ ПОСИЛАННЯ:")
        for link_data in real_links:
            link, title, channel_id, created_date, usage_count, channel_title, creator_id = link_data
            print(f"  📝 {title or 'Без назви'} - {channel_title}")
            print(f"    🔗 {link[:40]}...")
    
    return len(real_links), len(primary_links)

if __name__ == "__main__":
    real_count, primary_count = filter_real_links()
    
    if real_count == 5:
        print(f"\n✅ СИСТЕМА ПРАЦЮЄ ПРАВИЛЬНО!")
        print(f"🔧 Потрібно оновити Flask API щоб фільтрувати Primary links")
    else:
        print(f"\n⚠️ Потрібен додатковий аналіз")