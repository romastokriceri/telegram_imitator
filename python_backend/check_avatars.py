import os
import sqlite3

print("Current folder:", os.getcwd())
avatar_dir = "static/avatars"

if os.path.exists(avatar_dir):
    files = os.listdir(avatar_dir)
    jpg_files = [f for f in files if f.lower().endswith('.jpg')]
    print(f"Found {len(jpg_files)} JPG files")
    
    if jpg_files:
        # Assign to users
        conn = sqlite3.connect('analytics.db')
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM users WHERE avatar_path IS NULL OR avatar_path = ''")
        users = cursor.fetchall()
        
        import random
        for user in users:
            avatar = random.choice(jpg_files)
            cursor.execute("UPDATE users SET avatar_path = ? WHERE user_id = ?", (avatar, user[0]))
        
        conn.commit()
        conn.close()
        print(f"Assigned avatars to {len(users)} users")
    else:
        print("No JPG files found")
else:
    print("Folder not found")