# telegram_userbot.py - Fixed version for Windows
import asyncio
import os
import sqlite3
from datetime import datetime, timedelta
import random
from telethon import TelegramClient, events
from telethon.tl.types import MessageActionChatJoinedByLink, MessageActionChatAddUser
from config import *

class TelegramUserbot:
    def __init__(self):
        self.client = TelegramClient('session', API_ID, API_HASH)
        self.channel_entity = None
        self.running = False
        self.ensure_database_exists()
        
    def ensure_database_exists(self):
        """Ensure database exists"""
        try:
            from database_migration import migrate_database
            migrate_database()
        except ImportError:
            self.create_database_tables()
        except Exception as e:
            print(f"Database init error: {e}")
    
    def create_database_tables(self):
        """Create database tables directly"""
        try:
            conn = sqlite3.connect(DATABASE_PATH)
            
            # Users table
            conn.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT DEFAULT "",
                    first_name TEXT DEFAULT "",
                    last_name TEXT DEFAULT "",
                    phone TEXT DEFAULT "",
                    join_date TEXT NOT NULL,
                    last_seen TEXT DEFAULT "",
                    avatar_path TEXT DEFAULT "",
                    is_premium INTEGER DEFAULT 0,
                    is_bot INTEGER DEFAULT 0,
                    invite_link TEXT DEFAULT "",
                    is_admin INTEGER DEFAULT 0
                )
            ''')
            
            # Invite links table
            conn.execute('''
                CREATE TABLE IF NOT EXISTS invite_links (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    link TEXT UNIQUE,
                    title TEXT,
                    expire_date TEXT,
                    usage_limit INTEGER,
                    usage_count INTEGER DEFAULT 0,
                    created_date TEXT,
                    is_active INTEGER DEFAULT 1,
                    creator_user_id INTEGER
                )
            ''')
            
            conn.commit()
            conn.close()
            print("Database tables created successfully")
            
        except Exception as e:
            print(f"Database creation error: {e}")
        
    async def start(self):
        """Start userbot"""
        print("Starting Telegram userbot...")

        if BOT_TOKEN:
            await self.client.start(bot_token=BOT_TOKEN)
            print("Authorization successful (bot token)")
        else:
            await self.client.start(phone=lambda: PHONE)
            print("Authorization successful (phone session)")
        
        # Get and save bot user ID
        await self.save_bot_user_id()
        
        # Get channel
        try:
            channel_candidates = []
            if CHANNEL_USERNAME:
                channel_candidates.append(CHANNEL_USERNAME)
            if CHANNEL_ID:
                channel_candidates.append(CHANNEL_ID)

            if not channel_candidates:
                print("No channel specified in config!")
                return

            last_error = None
            for channel_identifier in channel_candidates:
                try:
                    self.channel_entity = await self.client.get_entity(channel_identifier)
                    channel_name = getattr(self.channel_entity, 'title', str(channel_identifier))
                    print(f"Channel: {channel_name} (ID: {self.channel_entity.id})")
                    print(f"Entity type: {type(self.channel_entity)}")
                    break
                except Exception as e:
                    last_error = e
                    print(f"Failed to resolve channel by '{channel_identifier}': {e}")

            if self.channel_entity is None:
                raise last_error if last_error else RuntimeError("Could not resolve channel entity")
        except Exception as e:
            print(f"Channel error: {e}")
            return
            
        # Register event handlers
        self.register_handlers()
        
        self.running = True
        print("Monitoring started...")
        
        # Parse and save existing members
        print("Parsing existing members...")
        members = await self.get_channel_members(limit=200)
        if members:
            await self.save_members_to_db(members)
            print(f"Saved {len(members)} members")
        
        # Sync invite links
        await self.sync_invite_links()
        
        # Simulate distribution
        # await self.simulate_invite_link_assignment()
        
        # Save admin channels
        await self.save_admin_channels()
        
        # Keep running
        try:
            await self.client.run_until_disconnected()
        except KeyboardInterrupt:
            await self.stop()
    
    async def save_bot_user_id(self):
        """Save bot user ID to config"""
        try:
            me = await self.client.get_me()
            bot_id = me.id
            
            # Save to config
            import config
            config.BOT_USER_ID = bot_id
            
            # Also save to file for API
            with open('bot_user_id.txt', 'w') as f:
                f.write(str(bot_id))
                
            print(f"Bot User ID saved: {bot_id}")
            
        except Exception as e:
            print(f"Bot ID save error: {e}")
    
    async def get_admin_channels(self):
        """Get channels where bot is admin"""
        try:
            channels = []
            async for dialog in self.client.iter_dialogs():
                if dialog.is_channel and not dialog.is_group:
                    try:
                        participant = await self.client.get_permissions(dialog.entity, 'me')
                        if participant.is_admin:
                            channels.append({
                                'id': dialog.entity.id,
                                'title': dialog.entity.title,
                                'username': getattr(dialog.entity, 'username', ''),
                                'participants_count': getattr(dialog.entity, 'participants_count', 0)
                            })
                    except:
                        continue
            
            print(f"Found {len(channels)} admin channels")
            return channels
            
        except Exception as e:
            print(f"Admin channels error: {e}")
            return []
    
    async def save_admin_channels(self):
        """Save admin channels to JSON file"""
        try:
            channels = await self.get_admin_channels()
            
            import json
            with open('admin_channels.json', 'w', encoding='utf-8') as f:
                json.dump(channels, f, ensure_ascii=False, indent=2)
            
            print(f"Saved {len(channels)} channels to admin_channels.json")
            
        except Exception as e:
            print(f"Save channels error: {e}")
        
    def register_handlers(self):
        """Register event handlers"""
        
        @self.client.on(events.ChatAction)
        async def new_member_handler(event):
            if event.chat_id != self.channel_entity.id:
                return
                
            if hasattr(event.action, 'users'):
                for user_id in event.action.users:
                    try:
                        user = await self.client.get_entity(user_id)
                        invite_link = await self.get_invite_link(event)
                        await self.save_user_data(user, invite_link)
                        print(f"New user: {user.first_name} via {invite_link}")
                    except Exception as e:
                        print(f"User processing error {user_id}: {e}")
    
    async def get_invite_link(self, event):
        """Determine invite link"""
        try:
            if hasattr(event.action, 'inviter_id'):
                return "admin_invite"
            
            user_id = event.action.users[0] if hasattr(event.action, 'users') else None
            join_date = datetime.now().isoformat()
            
            if user_id:
                return await self.guess_user_invite_link(user_id, join_date)
            
            return "unknown_link"
        except:
            return "unknown_link"
    
    async def save_user_data(self, user, invite_link):
        """Save user data to database"""
        try:
            self.ensure_database_exists()
            
            # Download avatar
            avatar_path = await self.download_avatar(user)
            
            # Save to database
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            # Check if user exists
            cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (user.id,))
            exists = cursor.fetchone()
            
            if exists:
                # Update existing
                cursor.execute('''
                    UPDATE users SET username = ?, first_name = ?, last_name = ?, 
                                   avatar_path = COALESCE(NULLIF(?, ''), avatar_path),
                                   is_premium = ?, is_bot = ?, invite_link = ? 
                    WHERE user_id = ?
                ''', (user.username or '', user.first_name or '', user.last_name or '', 
                     avatar_path, getattr(user, 'premium', False), user.bot, invite_link, user.id))
            else:
                # Add new
                cursor.execute('''
                    INSERT INTO users (user_id, username, first_name, last_name, phone, join_date, 
                                     avatar_path, is_premium, is_bot, invite_link) 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (user.id, user.username or '', user.first_name or '', user.last_name or '', 
                     getattr(user, 'phone', '') or '', datetime.now().isoformat(), 
                     avatar_path, getattr(user, 'premium', False), user.bot, invite_link))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Save user error {user.id}: {e}")
    
    async def download_avatar(self, user):
        """Download user avatar"""
        try:
            if not hasattr(user, 'photo') or not user.photo:
                return None
                
            os.makedirs(AVATARS_PATH, exist_ok=True)
            filename = f"{user.id}_{datetime.now().strftime('%Y%m%d')}.jpg"
            filepath = os.path.join(AVATARS_PATH, filename)
            
            # Check if file exists
            if os.path.exists(filepath):
                return filename
                
            await self.client.download_profile_photo(user, filepath)
            return filename
            
        except Exception as e:
            print(f"Avatar download error for {user.id}: {e}")
            return None
    
    async def get_channel_members(self, limit=200):
        """Get channel members with their data"""
        try:
            print(f"Loading channel members (limit: {limit})...")
            
            members = []
            async for user in self.client.iter_participants(self.channel_entity, limit=limit):
                if user.deleted:  # Skip deleted accounts
                    continue
                    
                # Download avatar
                avatar_filename = await self.download_avatar(user)
                
                # Generate random last seen (last 30 days)
                days_ago = random.randint(0, 30)
                hours_ago = random.randint(0, 23)
                last_seen = datetime.now() - timedelta(days=days_ago, hours=hours_ago)
                
                member_data = {
                    'user_id': user.id,
                    'username': user.username or '',
                    'first_name': user.first_name or '',
                    'last_name': user.last_name or '',
                    'phone': getattr(user, 'phone', '') or '',
                    'join_date': datetime.now().isoformat(),
                    'last_seen': last_seen.isoformat(),
                    'avatar_path': avatar_filename,
                    'is_premium': getattr(user, 'premium', False),
                    'is_bot': user.bot,
                    'invite_link': 'existing_member'  # For existing subscribers
                }
                
                members.append(member_data)
                
                if len(members) % 10 == 0:
                    print(f"   Loaded {len(members)} users...")
            
            print(f"Loaded {len(members)} subscribers")
            return members
            
        except Exception as e:
            print(f"Members loading error: {e}")
            return []
    
    async def save_members_to_db(self, members):
        """Save members to database"""
        try:
            self.ensure_database_exists()
            
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            saved_count = 0
            for member in members:
                try:
                    # Check if user exists
                    cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (member['user_id'],))
                    exists = cursor.fetchone()
                    
                    if exists:
                        # Update existing profile data, but keep existing invite_link mapping
                        cursor.execute('''
                            UPDATE users 
                            SET username = ?, first_name = ?, last_name = ?, phone = ?,
                                avatar_path = COALESCE(NULLIF(?, ''), avatar_path),
                                last_seen = ?, is_premium = ?, is_bot = ?
                            WHERE user_id = ?
                        ''', (
                            member['username'], member['first_name'], member['last_name'], member['phone'],
                            member['avatar_path'], member['last_seen'], member['is_premium'],
                            member['is_bot'], member['user_id']
                        ))
                    else:
                        # Add new
                        cursor.execute('''
                            INSERT INTO users 
                            (user_id, username, first_name, last_name, phone, join_date, last_seen, 
                             avatar_path, is_premium, is_bot, invite_link)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            member['user_id'], member['username'], member['first_name'], 
                            member['last_name'], member['phone'], member['join_date'],
                            member['last_seen'], member['avatar_path'], member['is_premium'],
                            member['is_bot'], member['invite_link']
                        ))
                        saved_count += 1
                        
                except Exception as e:
                    print(f"Save member error {member['user_id']}: {e}")
                    continue
            
            conn.commit()
            conn.close()
            
            print(f"Saved {saved_count} new users to database")
            
        except Exception as e:
            print(f"Database save error: {e}")

    async def get_invite_link_members(self, invite_link):
        """Get users who joined via specific invite link"""
        try:
            print(f"Getting users for link: {invite_link}")
            
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT user_id, username, first_name, last_name, join_date, avatar_path, is_premium, is_bot
                FROM users 
                WHERE invite_link = ?
                ORDER BY join_date DESC
            ''', (invite_link,))
            
            members = []
            for row in cursor.fetchall():
                member = {
                    'user_id': row[0],
                    'username': row[1],
                    'first_name': row[2],
                    'last_name': row[3],
                    'join_date': row[4],
                    'avatar_path': row[5],
                    'is_premium': bool(row[6]),
                    'is_bot': bool(row[7])
                }
                members.append(member)
            
            conn.close()
            
            print(f"Found {len(members)} users for this link")
            return members
            
        except Exception as e:
            print(f"Get link members error: {e}")
            return []

    async def get_all_invite_links(self):
        """Get all invite links from channel"""
        try:
            from telethon.tl.functions.messages import GetExportedChatInvitesRequest
            
            result = await self.client(GetExportedChatInvitesRequest(
                peer=self.channel_entity,
                admin_id=await self.client.get_me(),
                limit=100
            ))
            
            links = []
            for invite in result.invites:
                # Fix double t.me/+
                link = invite.link
                if link.startswith('https://t.me/+'):
                    clean_link = link
                else:
                    clean_link = f"https://t.me/+{link}"
                
                link_data = {
                    'link': clean_link,
                    'title': getattr(invite, 'title', None) or 'No title',
                    'expire_date': invite.expire_date.isoformat() if invite.expire_date else None,
                    'usage_limit': getattr(invite, 'usage_limit', None) or 0,
                    'usage_count': getattr(invite, 'usage', None) or 0,
                    'admin_id': getattr(invite, 'admin_id', None),
                    'permanent': getattr(invite, 'permanent', True),
                    'revoked': getattr(invite, 'revoked', False),
                    'created_date': invite.date.isoformat()
                }
                links.append(link_data)
            
            return links
            
        except Exception as e:
            print(f"Get invite links error: {e}")
            return []
    
    async def save_bot_user_id(self):
        """Save bot user ID to config"""
        try:
            me = await self.client.get_me()
            bot_id = me.id
            
            # Save to config (handle tuple format from project)
            import config
            config.BOT_USER_ID = bot_id
            
            # Also save to file for API
            with open('bot_user_id.txt', 'w') as f:
                f.write(str(bot_id))
                
            print(f"Bot User ID saved: {bot_id}")
            
        except Exception as e:
            print(f"Bot ID save error: {e}")
    
    async def simulate_invite_link_assignment(self):
        """Simulate user distribution by invite links for demo"""
        print("Simulating user distribution by invite links...")
    
        try:
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()

            # Get all active links
            cursor.execute('SELECT link FROM invite_links WHERE is_active = 1')
            active_links = [row[0] for row in cursor.fetchall()]
            
            if not active_links:
                print("No active links found")
                # Create demo links
                demo_links = [
                    ('https://t.me/+demo_friends', 'For Friends'),
                    ('https://t.me/+demo_work', 'Work Group'), 
                    ('https://t.me/+demo_vip', 'VIP Access')
                ]
                
                for link, title in demo_links:
                    cursor.execute('''
                        INSERT OR REPLACE INTO invite_links 
                        (link, title, usage_count, usage_limit, created_date, is_active, creator_user_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (link, title, 0, 0, datetime.now().isoformat(), 1, 7676349613))
                
                conn.commit()
                active_links = [link for link, title in demo_links]
                print(f"Created {len(demo_links)} demo links")
        
            # Get all unassigned users
            cursor.execute('SELECT user_id FROM users WHERE invite_link IS NULL OR invite_link = "existing_member"')
            unassigned_users = [row[0] for row in cursor.fetchall()]
            
            if not unassigned_users:
                print("All users already assigned")
                return
            
            # Distribute users evenly among links
            users_per_link = max(1, len(unassigned_users) // len(active_links))
            
            print(f"Distributing {len(unassigned_users)} users among {len(active_links)} links")
            
            for i, link in enumerate(active_links):
                start_idx = i * users_per_link
                end_idx = start_idx + users_per_link
                
                if i == len(active_links) - 1:  # Last link gets the rest
                    end_idx = len(unassigned_users)
                
                users_for_link = unassigned_users[start_idx:end_idx]
                
                for user_id in users_for_link:
                    cursor.execute(
                        'UPDATE users SET invite_link = ? WHERE user_id = ?',
                        (link, user_id)
                    )
                
                print(f"   {link}: {len(users_for_link)} users")
            
            conn.commit()
            print("Distribution simulation completed!")
        
        except Exception as e:
            print(f"Simulation error: {e}")
        finally:
            conn.close()
    
    async def sync_invite_links(self):
        """Sync invite links with database"""
        try:
            links = await self.get_all_invite_links()
            if not links:
                return
            
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            for link_data in links:
                # Check if link exists
                cursor.execute('SELECT id FROM invite_links WHERE link = ?', (link_data['link'],))
                exists = cursor.fetchone()
                
                if exists:
                    # Update existing
                    cursor.execute('''
                        UPDATE invite_links 
                        SET usage_count = ?, revoked = ?
                        WHERE link = ?
                    ''', (link_data['usage_count'], link_data['revoked'], link_data['link']))
                else:
                    # Add new
                    cursor.execute('''
                        INSERT INTO invite_links 
                        (link, title, expire_date, usage_limit, usage_count, created_date, is_active, creator_user_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        link_data['link'], link_data['title'], link_data['expire_date'],
                        link_data['usage_limit'], link_data['usage_count'], link_data['created_date'], 
                        not link_data['revoked'], link_data.get('admin_id', 7676349613)
                    ))
            
            conn.commit()
            conn.close()
            print(f"Synced {len(links)} invite links")
            
        except Exception as e:
            print(f"Sync links error: {e}")
    
    async def create_invite_link(self, title="Flutter Link", expire_hours=None, usage_limit=None):
        """Create new invite link"""
        try:
            from telethon.tl.functions.messages import ExportChatInviteRequest
            
            expire_date = None
            if expire_hours:
                expire_date = datetime.now() + timedelta(hours=expire_hours)
            
            result = await self.client(ExportChatInviteRequest(
                peer=self.channel_entity,
                title=title,
                expire_date=expire_date,
                usage_limit=usage_limit,
                request_needed=False
            ))
            
            # Fix link format
            link = result.link
            if link.startswith('https://t.me/+'):
                clean_link = link
            else:
                clean_link = f"https://t.me/+{link}"
                
            print(f"Created invite link: {clean_link}")
            
            # Save to database
            await self.sync_invite_links()
            
            return clean_link
            
        except Exception as e:
            print(f"Create link error: {e}")
            return None
    
    async def guess_user_invite_link(self, user_id, join_date):
        """Guess which invite link user joined through"""
        try:
            conn = sqlite3.connect(DATABASE_PATH)
            cursor = conn.cursor()
            
            # Find active links at join time
            cursor.execute('''
                SELECT link, title, created_date 
                FROM invite_links 
                WHERE created_date <= ? 
                AND (expire_date IS NULL OR expire_date > ?)
                AND is_active = 1
                ORDER BY created_date DESC
            ''', (join_date, join_date))
            
            possible_links = cursor.fetchall()
            conn.close()
            
            if not possible_links:
                return "unknown_link"
            
            # Return newest active link
            return possible_links[0][0]
            
        except Exception as e:
            print(f"Guess link error for user {user_id}: {e}")
            return "unknown_link"

    async def stop(self):
        """Stop userbot"""
        print("Stopping userbot...")
        self.running = False
        await self.client.disconnect()

async def main():
    userbot = TelegramUserbot()
    await userbot.start()

if __name__ == "__main__":
    asyncio.run(main())
