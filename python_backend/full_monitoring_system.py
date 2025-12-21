# full_monitoring_system.py - Повна система моніторингу invite links
import asyncio
import sqlite3
import schedule
import time
import threading
from datetime import datetime, timedelta
from telethon import TelegramClient, events
from telethon.tl.functions.channels import GetParticipantsRequest, GetFullChannelRequest
from telethon.tl.functions.messages import GetExportedChatInvitesRequest
from telethon.tl.types import ChannelParticipantsAdmins, ChatAdminRights
from config import *

class TelegramMonitoringSystem:
    def __init__(self):
        self.client = TelegramClient('monitoring_session', API_ID, API_HASH)
        self.channel_entity = None
        self.running = False
        self.ensure_database()
    
    def ensure_database(self):
        """Ініціалізація бази даних"""
        try:
            from database_migration import migrate_database
            migrate_database()
        except Exception as e:
            print(f"❌ Помилка ініціалізації БД: {e}")
    
    async def start_monitoring(self):
        """Запуск системи моніторингу"""
        print("🚀 Запуск системи моніторингу Telegram...")
        
        await self.client.start(phone=lambda: PHONE)
        
        # Отримання каналу
        channel_identifier = CHANNEL_ID if not CHANNEL_USERNAME else CHANNEL_USERNAME
        self.channel_entity = await self.client.get_entity(channel_identifier)
        
        channel_name = getattr(self.channel_entity, 'title', 'Невідомий канал')
        print(f"✅ Підключено до каналу: {channel_name}")
        
        # Реєстрація обробників подій
        self.register_event_handlers()
        
        # Початкова синхронізація
        await self.sync_all_data()
        
        # Запуск планувальника
        self.start_scheduler()
        
        self.running = True
        print("📡 Система моніторингу активна...")
        
        try:
            await self.client.run_until_disconnected()
        except KeyboardInterrupt:
            await self.stop_monitoring()
    
    def register_event_handlers(self):
        """Реєстрація обробників подій в реальному часі"""
        
        @self.client.on(events.ChatAction)
        async def new_member_handler(event):
            """Обробка нових підписників"""
            if event.chat_id != self.channel_entity.id:
                return
            
            if hasattr(event.action, 'users'):
                for user_id in event.action.users:
                    try:
                        user = await self.client.get_entity(user_id)
                        invite_link = await self.detect_invite_link(event, user_id)
                        await self.save_new_member(user, invite_link)
                        
                        print(f"👤 Новий підписник: {user.first_name} через {invite_link}")
                        
                    except Exception as e:
                        print(f"❌ Помилка обробки користувача {user_id}: {e}")
    
    async def detect_invite_link(self, event, user_id):
        """Визначення через яке посилання приєднався користувач"""
        try:
            # Спробуємо отримати invite link з event
            if hasattr(event.action, 'invite_link'):
                return event.action.invite_link
            
            # Логіка на основі часу створення посилань
            join_time = datetime.now()
            
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            # Знаходимо активні посилання на момент приєднання
            cursor.execute('''
                SELECT link FROM invite_links 
                WHERE is_active = 1 
                AND created_date <= ? 
                AND (expire_date IS NULL OR expire_date > ?)
                ORDER BY created_date DESC
                LIMIT 1
            ''', (join_time.isoformat(), join_time.isoformat()))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                return result[0]
            
            return "unknown_link"
            
        except Exception as e:
            print(f"❌ Помилка визначення invite link: {e}")
            return "unknown_link"
    
    async def save_new_member(self, user, invite_link):
        """Збереження нового підписника в БД"""
        try:
            # Завантаження аватарки
            avatar_path = await self.download_user_avatar(user)
            
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            # Перевіряємо чи існує користувач
            cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (user.id,))
            exists = cursor.fetchone()
            
            if not exists:
                cursor.execute('''
                    INSERT INTO users 
                    (user_id, username, first_name, last_name, phone, join_date, 
                     last_seen, avatar_path, is_premium, is_bot, invite_link, is_admin)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    user.id,
                    user.username or '',
                    user.first_name or '',
                    user.last_name or '',
                    getattr(user, 'phone', '') or '',
                    datetime.now().isoformat(),
                    datetime.now().isoformat(),
                    avatar_path,
                    getattr(user, 'premium', False),
                    user.bot,
                    invite_link,
                    False  # Нові користувачі не адміни
                ))
                
                conn.commit()
                print(f"💾 Збережено нового користувача: {user.first_name}")
            
            conn.close()
            
        except Exception as e:
            print(f"❌ Помилка збереження користувача: {e}")
    
    async def download_user_avatar(self, user):
        """Завантаження аватарки користувача"""
        try:
            if not user.photo:
                return None
            
            import os
            os.makedirs(AVATARS_PATH, exist_ok=True)
            
            filename = f"{user.id}_{datetime.now().strftime('%Y%m%d')}.jpg"
            filepath = os.path.join(AVATARS_PATH, filename)
            
            if not os.path.exists(filepath):
                await self.client.download_profile_photo(user, filepath)
            
            return filename
            
        except Exception as e:
            print(f"⚠️ Не вдалося завантажити аватарку для {user.id}: {e}")
            return None
    
    async def sync_channel_admins(self):
        """Синхронізація адміністраторів каналу"""
        print("👑 Синхронізація адміністраторів каналу...")
        
        try:
            # Отримання адміністраторів
            admins = await self.client(GetParticipantsRequest(
                channel=self.channel_entity,
                filter=ChannelParticipantsAdmins(),
                offset=0,
                limit=200,
                hash=0
            ))
            
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            # Спочатку скидаємо всіх як не-адмінів
            cursor.execute('UPDATE users SET is_admin = 0')
            
            admin_count = 0
            for participant in admins.participants:
                if hasattr(participant, 'user_id'):
                    user_id = participant.user_id
                    
                    # Отримуємо детальну інформацію про адміна
                    try:
                        user = await self.client.get_entity(user_id)
                        avatar_path = await self.download_user_avatar(user)
                        
                        # Оновлюємо або додаємо адміна
                        cursor.execute('''
                            INSERT OR REPLACE INTO users 
                            (user_id, username, first_name, last_name, phone, join_date, 
                             last_seen, avatar_path, is_premium, is_bot, invite_link, is_admin)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            user.id,
                            user.username or '',
                            user.first_name or '',
                            user.last_name or '',
                            getattr(user, 'phone', '') or '',
                            datetime.now().isoformat(),
                            datetime.now().isoformat(),
                            avatar_path,
                            getattr(user, 'premium', False),
                            user.bot,
                            'admin_member',
                            True  # Це адміністратор
                        ))
                        
                        admin_count += 1
                        admin_name = f"{user.first_name} {user.last_name}".strip()
                        print(f"   👑 {admin_name} (@{user.username or 'no_username'})")
                        
                    except Exception as e:
                        print(f"❌ Помилка обробки адміна {user_id}: {e}")
            
            conn.commit()
            conn.close()
            
            print(f"✅ Синхронізовано {admin_count} адміністраторів")
            
        except Exception as e:
            print(f"❌ Помилка синхронізації адміністраторів: {e}")
    
    async def sync_invite_links_stats(self):
        """Синхронізація статистики invite links"""
        print("🔗 Синхронізація invite links...")
        
        try:
            me = await self.client.get_me()
            
            # Отримання всіх invite links
            result = await self.client(GetExportedChatInvitesRequest(
                peer=self.channel_entity,
                admin_id=None,  # Всі адміни
                limit=100,
                offset_date=None,
                offset_link=""
            ))
            
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            links_updated = 0
            for invite in result.invites:
                # Оновлення статистики
                cursor.execute('''
                    UPDATE invite_links 
                    SET usage_count = ?, title = ?, creator_user_id = ?
                    WHERE link = ?
                ''', (
                    getattr(invite, 'usage', 0),
                    getattr(invite, 'title', 'Без назви'),
                    getattr(invite, 'admin_id', None),
                    invite.link
                ))
                
                if cursor.rowcount == 0:
                    # Додавання нового посилання
                    cursor.execute('''
                        INSERT INTO invite_links 
                        (link, title, usage_count, created_date, is_active, creator_user_id)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (
                        invite.link,
                        getattr(invite, 'title', 'Без назви'),
                        getattr(invite, 'usage', 0),
                        invite.date.isoformat(),
                        not getattr(invite, 'revoked', False),
                        getattr(invite, 'admin_id', None)
                    ))
                
                links_updated += 1
            
            conn.commit()
            conn.close()
            
            print(f"✅ Оновлено {links_updated} invite links")
            
        except Exception as e:
            print(f"❌ Помилка синхронізації invite links: {e}")
    
    async def sync_all_data(self):
        """Повна синхронізація всіх даних"""
        print("🔄 Повна синхронізація даних...")
        
        await self.sync_channel_admins()
        await self.sync_invite_links_stats()
        
        print("✅ Синхронізація завершена")
    
    def start_scheduler(self):
        """Запуск планувальника для автоматичного оновлення"""
        schedule.every(5).minutes.do(self.run_sync_job)
        
        def run_scheduler():
            while self.running:
                schedule.run_pending()
                time.sleep(30)  # Перевірка кожні 30 секунд
        
        scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
        scheduler_thread.start()
        
        print("⏰ Планувальник активний (оновлення кожні 5 хвилин)")
    
    def run_sync_job(self):
        """Запуск синхронізації в окремому потоці"""
        def sync_wrapper():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self.sync_all_data())
            loop.close()
        
        sync_thread = threading.Thread(target=sync_wrapper, daemon=True)
        sync_thread.start()
    
    async def stop_monitoring(self):
        """Зупинка системи моніторингу"""
        print("🛑 Зупинка системи моніторингу...")
        self.running = False
        await self.client.disconnect()

async def main():
    """Головна функція"""
    monitoring_system = TelegramMonitoringSystem()
    await monitoring_system.start_monitoring()

if __name__ == "__main__":
    # Встановлення додаткових залежностей
    try:
        import schedule
    except ImportError:
        print("📦 Встановлення schedule...")
        import subprocess
        subprocess.run(['pip', 'install', 'schedule'])
        import schedule
    
    asyncio.run(main())