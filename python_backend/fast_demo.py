import sqlite3
import os
import random

# Підключаємось до бази
conn = sqlite3.connect('analytics.db')
cursor = conn.cursor()

# Отримуємо всіх користувачів без аватарок
cursor.execute('SELECT user_id, first_name FROM users WHERE (avatar_path IS NULL OR avatar_path = \"\") AND is_admin = 0')
users_without_avatars = cursor.fetchall()

# Отримуємо список аватарок з папки
avatar_dir = 'D:\Telegram_imitator\python_backend\static\avatars'
if os.path.exists(avatar_dir):
    avatar_files = [f for f in os.listdir(avatar_dir) if f.endswith('.jpg')]
    print(f'Знайдено {len(avatar_files)} аватарок')
    print(f'Користувачів без аватарок: {len(users_without_avatars)}')
    
    # Призначаємо рандомні аватарки
    for user_id, name in users_without_avatars:
        random_avatar = random.choice(avatar_files)
        cursor.execute('UPDATE users SET avatar_path = ? WHERE user_id = ?', (random_avatar, user_id))
        print(f'{name} -> {random_avatar}')
    
    conn.commit()
    print(f'Призначено аватарки {len(users_without_avatars)} користувачам')
else:
    print('Папка static/avatars не знайдена')

conn.close()