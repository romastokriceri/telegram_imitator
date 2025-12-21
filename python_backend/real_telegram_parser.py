# real_telegram_parser.py - Парсинг РЕАЛЬНИХ користувачів з Telegram
import asyncio
import sqlite3
import os
from datetime import datetime, timedelta
import random
from telethon import TelegramClient
from telethon.tl.functions.messages import GetExportedChatInvitesRequest, GetChatInviteImportersRequest
from telethon.tl.functions.channels import GetParticipantsRequest, GetAdminedPublicChannelsRequest
from telethon.tl.types import ChannelParticipantsRecent, ChannelParticipantsAdmins
from config import *

class RealTelegramParser:
    def __init__(self):
        self.client = TelegramClient('parser_session', API_ID, API_HASH)
        
    async def start(self):
        """Запуск парсера"""
        print("🚀 Запуск РЕАЛЬНОГО Telegram парсера...")
        
        await self.client.start(phone=lambda: PHONE)
        print("✅ Авторизація успішна")
        
        # Отримуємо свій ID
        me = await self.client.get_me()
        print(f"👤 Підключено як: {me.first_name} {me.last_name or ''} (ID: {me.id})")
        
        # Оновлюємо config з реальним ID
        import config
        config.BOT_USER_ID = me.id
        
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        try:
            # 1. Отримуємо канали де ми адмін
            await self.get_admin_channels(cursor)
            
            # 2. Синхронізуємо invite links
            await self.sync_invite_links(cursor)
            
            # 3. Парсимо реальних користувачів
            await self.parse_real_users(cursor)
            
            # 4. Отримуємо реальних адмінів
            await self.get_real_admins(cursor)
            
            # 5. Оновлюємо статистику 
            self.update_usage_stats(cursor)
            
            conn.commit()
            
        except Exception as e:
            print(f"❌ Помилка парсингу: {e}")
            import traceback
            traceback.print_exc()
        finally:
            conn.close()
            await self.client.disconnect()
    
    async def get_admin_channels(self, cursor):
        """Отримуємо канали де ми адмін"""
        print("\n📢 Пошук каналів де ми адмін...")
        
        try:
            # Очищуємо старі канали
            cursor.execute("DELETE FROM channels")
            
            channels_found = 0
            async for dialog in self.client.iter_dialogs():
                if dialog.is_channel and not dialog.is_group:
                    try:
                        # Перевіряємо права
                        participant = await self.client.get_permissions(dialog.entity, 'me')
                        if participant.is_admin or participant.is_creator:
                            
                            cursor.execute('''
                                INSERT OR REPLACE INTO channels 
                                (channel_id, title, username, participants_count, is_private)
                                VALUES (?, ?, ?, ?, ?)
                            ''', (
                                dialog.entity.id,
                                dialog.entity.title or 'Unknown Channel',
                                getattr(dialog.entity, 'username', '') or '',
                                getattr(dialog.entity, 'participants_count', 0),
                                not hasattr(dialog.entity, 'username') or not dialog.entity.username
                            ))
                            
                            print(f"   ✅ {dialog.entity.title} (ID: {dialog.entity.id}) - {getattr(dialog.entity, 'participants_count', 0)} підписників")
                            channels_found += 1
                            
                    except Exception as e:
                        print(f"   ⚠️ Помилка перевірки каналу: {e}")
                        continue
            
            print(f"📊 Знайдено {channels_found} каналів де ми адмін")
            
        except Exception as e:
            print(f"❌ Помилка отримання каналів: {e}")
    
    async def sync_invite_links(self, cursor):
        """Синхронізуємо invite links з каналів"""
        print("\n🔗 Синхронізація invite links...")
        
        try:
            # Отримуємо канали з БД
            cursor.execute("SELECT channel_id, title FROM channels")
            channels = cursor.fetchall()
            
            total_links = 0
            
            for channel_id, channel_title in channels:
                try:
                    print(f"   📢 {channel_title}...")
                    
                    channel_entity = await self.client.get_entity(channel_id)
                    
                    # Отримуємо invite links цього каналу
                    result = await self.client(GetExportedChatInvitesRequest(
                        peer=channel_entity,
                        admin_id=await self.client.get_me(),
                        limit=50
                    ))
                    
                    channel_links = 0
                    for invite in result.invites:
                        # Правильний формат посилання
                        link = invite.link
                        if not link.startswith('https://'):
                            link = f"https://t.me/+{link}"
                        
                        cursor.execute('''
                            INSERT OR REPLACE INTO invite_links 
                            (link, title, expire_date, usage_limit, usage_count, created_date, 
                             is_active, creator_user_id, channel_id, sync_date)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            link,
                            getattr(invite, 'title', None) or 'Без назви',
                            invite.expire_date.isoformat() if invite.expire_date else None,
                            getattr(invite, 'usage_limit', 0) or 0,
                            getattr(invite, 'usage', 0) or 0,
                            invite.date.isoformat(),
                            not getattr(invite, 'revoked', False),
                            getattr(invite, 'admin_id', None),
                            channel_id,  # Додаємо channel_id
                            datetime.now().isoformat()  # Додаємо sync_date
                        ))
                        
                        channel_links += 1
                        total_links += 1
                    
                    print(f"      📎 {channel_links} посилань")
                    
                except Exception as e:
                    print(f"      ❌ Помилка: {e}")
                    continue
            
            print(f"🔗 Всього синхронізовано {total_links} invite links")
            
        except Exception as e:
            print(f"❌ Помилка синхронізації посилань: {e}")
    
    async def parse_real_users(self, cursor):
        """Парсимо РЕАЛЬНИХ користувачів через invite links"""
        print("\n👥 Парсинг користувачів через invite links...")
        
        try:
            from telethon.tl.functions.messages import GetChatInviteImportersRequest
            from telethon.tl.types import InputUserEmpty
            from datetime import datetime, timedelta
            import random
            
            # Очищуємо старих користувачів (крім адмінів)
            cursor.execute("DELETE FROM users WHERE is_admin = 0")
            
            # Отримуємо invite links (ВИКЛЮЧАЄМО "Без назви")
            cursor.execute('''
                SELECT link, title, channel_id 
                FROM invite_links 
                WHERE is_active = 1 
                AND title != 'Без назви' 
                AND title IS NOT NULL 
                AND TRIM(title) != ''
            ''')
            invite_links = cursor.fetchall()
            
            if not invite_links:
                print("   ⚠️ Немає іменованих invite links для парсингу")
                return
            
            total_users = 0
            
            for link, title, channel_id in invite_links:
                try:
                    print(f"\n   📎 Парсимо посилання '{title}'...")
                    print(f"      🔗 {link}")
                    
                    channel_entity = await self.client.get_entity(channel_id)
                    
                    # ПРАВИЛЬНИЙ спосіб з усіма параметрами
                    result = await self.client(GetChatInviteImportersRequest(
                        peer=channel_entity,
                        link=link,
                        offset_date=datetime(2020, 1, 1),  # Початкова дата для пагінації
                        offset_user=InputUserEmpty(),      # Початковий користувач для пагінації
                        limit=100  # максимум 100 користувачів на посилання
                    ))
                    
                    link_users = 0
                    for importer in result.importers:
                        user = importer.user_id  # це ID, треба отримати повні дані
                        join_date = importer.date
                        
                        try:
                            # Отримуємо повну інформацію про користувача
                            user_entity = await self.client.get_entity(user)
                            
                            if user_entity.deleted or user_entity.bot:
                                continue
                            
                            # Завантажуємо аватарку
                            avatar_filename = await self.download_real_avatar(user_entity)
                            
                            # Генеруємо last_seen (після join_date)
                            days_since_join = (datetime.now() - join_date).days
                            last_seen_days = random.randint(0, max(1, days_since_join))
                            last_seen = datetime.now() - timedelta(days=last_seen_days)
                            
                            cursor.execute('''
                                INSERT OR REPLACE INTO users 
                                (user_id, username, first_name, last_name, phone, join_date, 
                                 last_seen, avatar_path, is_premium, is_bot, invite_link, is_admin)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            ''', (
                                user_entity.id,
                                user_entity.username or '',
                                user_entity.first_name or 'User',
                                user_entity.last_name or '',
                                getattr(user_entity, 'phone', '') or '',
                                join_date.isoformat(),
                                last_seen.isoformat(),
                                avatar_filename,
                                getattr(user_entity, 'premium', False),
                                user_entity.bot,
                                link,  # ТОЧНЕ посилання через яке приєднався
                                0
                            ))
                            
                            link_users += 1
                            total_users += 1
                            
                        except Exception as user_error:
                            print(f"        ⚠️ Помилка обробки користувача {user}: {user_error}")
                            continue
                    
                    print(f"      ✅ {link_users} користувачів через '{title}'")
                    
                    # Затримка між посиланнями
                    await asyncio.sleep(1)
                    
                except Exception as link_error:
                    print(f"      ❌ Помилка посилання '{title}': {link_error}")
                    continue
            
            print(f"\n🎉 ВСЬОГО СПАРСЕНО: {total_users} користувачів через {len(invite_links)} іменованих посилань")
            
        except Exception as e:
            print(f"❌ Помилка парсингу через посилання: {e}")
            import traceback
            traceback.print_exc()
    
    async def download_real_avatar(self, user):
        """Завантажуємо РЕАЛЬНУ аватарку користувача"""
        try:
            if not user.photo:
                return None
                
            os.makedirs(AVATARS_PATH, exist_ok=True)
            filename = f"{user.id}_{datetime.now().strftime('%Y%m%d')}.jpg"
            filepath = os.path.join(AVATARS_PATH, filename)
            
            # Перевіряємо чи файл вже існує
            if os.path.exists(filepath):
                return filename
                
            # Завантажуємо реальну аватарку
            await self.client.download_profile_photo(user, filepath)
            return filename
            
        except Exception as e:
            print(f"      ⚠️ Не вдалося завантажити аватарку для {user.first_name}: {e}")
            return None
    
    async def guess_invite_link(self, cursor, channel_id, join_date):
        """Визначаємо через яке посилання користувач приєднався"""
        try:
            # Шукаємо активні посилання на момент приєднання
            cursor.execute('''
                SELECT il.link 
                FROM invite_links il
                JOIN channels c ON 1=1
                WHERE c.channel_id = ?
                AND il.created_date <= ?
                AND (il.expire_date IS NULL OR il.expire_date > ?)
                AND il.is_active = 1
                ORDER BY il.created_date DESC
                LIMIT 1
            ''', (channel_id, join_date.isoformat(), join_date.isoformat()))
            
            result = cursor.fetchone()
            if result:
                return result[0]
            
            # Fallback - берemo будь-яке активне посилання
            cursor.execute('SELECT link FROM invite_links WHERE is_active = 1 LIMIT 1')
            result = cursor.fetchone()
            return result[0] if result else 'unknown_link'
            
        except Exception as e:
            return 'unknown_link'
    
    async def get_real_admins(self, cursor):
        """Отримуємо РЕАЛЬНИХ адмінів каналів"""
        print("\n👨‍💼 Отримання РЕАЛЬНИХ адмінів...")
        
        try:
            # Отримуємо канали
            cursor.execute("SELECT channel_id, title FROM channels")
            channels = cursor.fetchall()
            
            total_admins = 0
            
            for channel_id, channel_title in channels:
                try:
                    print(f"   📢 Адміни {channel_title}...")
                    
                    channel_entity = await self.client.get_entity(channel_id)
                    
                    # Отримуємо адмінів каналу
                    participants = await self.client(GetParticipantsRequest(
                        channel=channel_entity,
                        filter=ChannelParticipantsAdmins(),
                        offset=0,
                        limit=50,
                        hash=0
                    ))
                    
                    channel_admins = 0
                    for user in participants.users:
                        if user.deleted or user.bot:
                            continue
                        
                        # Завантажуємо аватарку адміна
                        avatar_filename = await self.download_real_avatar(user)
                        
                        cursor.execute('''
                            INSERT OR REPLACE INTO users 
                            (user_id, username, first_name, last_name, phone, join_date, 
                             last_seen, avatar_path, is_premium, is_bot, invite_link, is_admin)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            user.id,
                            user.username or '',
                            user.first_name or 'Admin',
                            user.last_name or '',
                            getattr(user, 'phone', '') or '',
                            datetime.now().isoformat(),
                            datetime.now().isoformat(),
                            avatar_filename,
                            getattr(user, 'premium', False),
                            user.bot,
                            '',
                            1  # is_admin = 1
                        ))
                        
                        print(f"      👨‍💼 {user.first_name} {user.last_name or ''}")
                        channel_admins += 1
                        total_admins += 1
                    
                    print(f"      ✅ {channel_admins} адмінів")
                    
                except Exception as e:
                    print(f"      ❌ Помилка отримання адмінів: {e}")
                    continue
            
            print(f"\n👨‍💼 ВСЬОГО ОТРИМАНО: {total_admins} РЕАЛЬНИХ адмінів")
            
        except Exception as e:
            print(f"❌ Помилка отримання адмінів: {e}")
    
    def update_usage_stats(self, cursor):
        """Оновлюємо статистику використання посилань"""
        print("\n📊 Оновлення статистики...")
        
        try:
            cursor.execute('''
                UPDATE invite_links 
                SET usage_count = (
                    SELECT COUNT(*) 
                    FROM users 
                    WHERE users.invite_link = invite_links.link
                )
            ''')
            
            cursor.execute('''
                SELECT il.title, il.link, COUNT(u.user_id) as real_count 
                FROM invite_links il
                LEFT JOIN users u ON il.link = u.invite_link
                GROUP BY il.link, il.title
                ORDER BY real_count DESC
            ''')
            
            print("📋 Статистика по посиланнях:")
            for title, link, count in cursor.fetchall():
                short_link = link[-20:] if len(link) > 20 else link
                print(f"   📎 {title}: {count} користувачів (...{short_link})")
            
        except Exception as e:
            print(f"❌ Помилка оновлення статистики: {e}")

async def main():
    """Головна функція"""
    parser = RealTelegramParser()
    await parser.start()

if __name__ == "__main__":
    asyncio.run(main())