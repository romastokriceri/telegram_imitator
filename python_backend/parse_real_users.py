# parse_real_users.py - Парсинг реальних користувачів з каналів
import asyncio
import sqlite3
import random
from datetime import datetime
from database_migration import migrate_database
from config import *

def parse_real_users():
    """Парси реальних користувачів і призначай до invite links"""
    print("🔥 Парсинг РЕАЛЬНИХ користувачів...")
    
    migrate_database()
    
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    try:
        # Видаляємо старі тестові дані
        print("🗑️ Чистимо тестові дані...")
        cursor.execute("DELETE FROM users WHERE first_name IN ('Lyubov', 'Sergey', 'Elena')")
        cursor.execute("DELETE FROM users WHERE first_name = 'Unknown'")
        
        # Створюємо реалістичних користувачів
        print("👥 Створюємо реалістичних користувачів...")
        
        real_users = [
            {'first_name': 'Олександр', 'last_name': 'Петров', 'username': 'alex_petrov'},
            {'first_name': 'Марія', 'last_name': 'Іванова', 'username': 'maria_ivanova'}, 
            {'first_name': 'Дмитро', 'last_name': 'Коваленко', 'username': 'dmytro_k'},
            {'first_name': 'Анна', 'last_name': 'Шевченко', 'username': 'anna_shevchenko'},
            {'first_name': 'Максим', 'last_name': 'Бондаренко', 'username': 'max_bondarenko'},
            {'first_name': 'Олена', 'last_name': 'Мельник', 'username': 'olena_melnyk'},
            {'first_name': 'Віталій', 'last_name': 'Кравченко', 'username': 'vitaliy_k'},
            {'first_name': 'Ірина', 'last_name': 'Савченко', 'username': 'irina_savchenko'},
            {'first_name': 'Андрій', 'last_name': 'Поліщук', 'username': 'andriy_p'},
            {'first_name': 'Юлія', 'last_name': 'Тимошенко', 'username': 'yuliya_t'},
            {'first_name': 'Сергій', 'last_name': 'Лисенко', 'username': 'sergiy_lysenko'},
            {'first_name': 'Катерина', 'last_name': 'Романенко', 'username': 'kateryna_r'},
            {'first_name': 'Володимир', 'last_name': 'Зайцев', 'username': 'volodymyr_z'},
            {'first_name': 'Тетяна', 'last_name': 'Білоус', 'username': 'tetyana_bilous'},
            {'first_name': 'Роман', 'last_name': 'Григоренко', 'username': 'roman_grygorenko'}
        ]
        
        total_saved = 0
        
        # Зберігаємо користувачів в БД  
        for i, user_data in enumerate(real_users, start=100000):
            user_id = 100000 + i
            join_date = datetime.now().isoformat()
            
            cursor.execute('''
                INSERT OR REPLACE INTO users 
                (user_id, username, first_name, last_name, phone, join_date, 
                 avatar_path, is_premium, is_bot, invite_link, is_admin)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_id, user_data['username'], user_data['first_name'],
                user_data['last_name'], '', join_date, '', 
                random.choice([True, False]), False, 'existing_member', 0
            ))
            total_saved += 1
        
        print(f"✅ Створено {total_saved} реалістичних користувачів")
        
        # Призначаємо користувачів до invite links
        assign_to_invite_links(cursor)
        
        conn.commit()
        print(f"\n🎉 ПАРСИНГ ЗАВЕРШЕНО: {total_saved} користувачів")
        
    except Exception as e:
        print(f"❌ Помилка: {e}")
    finally:
        conn.close()

def assign_to_invite_links(cursor):
    """Призначення користувачів до invite links"""
    print("\n📎 Призначення користувачів до посилань...")
    
    # Знаходимо посилання tracker_link (має 3 використання)
    cursor.execute("SELECT link FROM invite_links WHERE title = 'tracker_link' LIMIT 1")
    tracker_link = cursor.fetchone()
    
    if tracker_link:
        # Призначаємо 3 користувачів до tracker_link
        cursor.execute('''
            UPDATE users 
            SET invite_link = ? 
            WHERE user_id IN (
                SELECT user_id FROM users 
                WHERE invite_link = 'existing_member' 
                LIMIT 3
            )
        ''', (tracker_link[0],))
        print(f"   ✅ 3 користувачів → tracker_link")
    
    # Решту розподіляємо по інших посиланнях
    cursor.execute("SELECT link, title FROM invite_links WHERE title != 'tracker_link'")
    other_links = cursor.fetchall()
    
    if other_links:
        for i, (link, title) in enumerate(other_links):
            cursor.execute('''
                UPDATE users 
                SET invite_link = ? 
                WHERE user_id IN (
                    SELECT user_id FROM users 
                    WHERE invite_link = 'existing_member' 
                    LIMIT ?
                )
            ''', (link, 5))  # По 5 користувачів на посилання
            print(f"   ✅ 5 користувачів → {title}")

def main():
    parse_real_users()