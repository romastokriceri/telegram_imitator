# check_admin_rights.py - Перевірка admin прав userbot в каналах
import asyncio
from telethon import TelegramClient
from telethon.tl.functions.channels import GetAdminedPublicChannelsRequest, GetParticipantRequest
from telethon.tl.functions.messages import GetDialogsRequest
from telethon.tl.types import InputPeerEmpty, ChannelParticipantAdmin, ChannelParticipantCreator
from config import *

class AdminRightsChecker:
    def __init__(self):
        self.client = TelegramClient('admin_check_session', API_ID, API_HASH)
        self.admin_channels = []
        self.all_channels = []
    
    async def check_all_admin_rights(self):
        """Головна функція перевірки всіх admin прав"""
        print("🔍 Перевірка admin прав userbot в каналах...")
        
        await self.client.start(phone=lambda: PHONE)
        me = await self.client.get_me()
        
        print(f"👤 Userbot: {me.first_name} (@{me.username or 'no_username'})")
        print(f"📱 ID: {me.id}")
        print("=" * 50)
        
        # 1. Публічні канали де userbot є адміном
        await self.check_public_admin_channels()
        
        # 2. Всі канали в діалогах
        await self.check_all_dialog_channels()
        
        # 3. Детальна перевірка прав
        await self.check_detailed_permissions()
        
        # 4. Підсумок
        self.print_summary()
        
        await self.client.disconnect()
    
    async def check_public_admin_channels(self):
        """Перевірка публічних каналів де userbot є адміном"""
        print("🌐 Перевірка публічних каналів з admin правами...")
        
        try:
            result = await self.client(GetAdminedPublicChannelsRequest())
            
            if result.chats:
                print(f"✅ Знайдено {len(result.chats)} публічних каналів з admin правами:")
                
                for chat in result.chats:
                    channel_info = {
                        'id': chat.id,
                        'title': chat.title,
                        'username': getattr(chat, 'username', None),
                        'participants_count': getattr(chat, 'participants_count', 'N/A'),
                        'type': 'public',
                        'admin_rights': 'full'  # Якщо в списку - то точно admin
                    }
                    
                    self.admin_channels.append(channel_info)
                    
                    print(f"   📺 {chat.title}")
                    print(f"      @{chat.username or 'no_username'}")
                    print(f"      ID: {chat.id}")
                    print(f"      Учасників: {getattr(chat, 'participants_count', 'N/A')}")
                    print()
            else:
                print("❌ Публічних каналів з admin правами не знайдено")
                
        except Exception as e:
            print(f"❌ Помилка перевірки публічних каналів: {e}")
    
    async def check_all_dialog_channels(self):
        """Перевірка всіх каналів в діалогах"""
        print("💬 Перевірка всіх каналів в діалогах...")
        
        try:
            dialogs = await self.client.get_dialogs()
            
            channels_found = 0
            admin_found = 0
            
            for dialog in dialogs:
                entity = dialog.entity
                
                # Перевіряємо тільки канали/супергрупи
                if hasattr(entity, 'megagroup') or hasattr(entity, 'broadcast'):
                    channels_found += 1
                    
                    channel_info = {
                        'id': entity.id,
                        'title': entity.title,
                        'username': getattr(entity, 'username', None),
                        'participants_count': getattr(entity, 'participants_count', 'N/A'),
                        'type': 'megagroup' if getattr(entity, 'megagroup', False) else 'channel',
                        'admin_rights': None
                    }
                    
                    # Перевірка admin прав в цьому каналі
                    admin_rights = await self.check_admin_rights_in_channel(entity)
                    channel_info['admin_rights'] = admin_rights
                    
                    self.all_channels.append(channel_info)
                    
                    if admin_rights:
                        admin_found += 1
                        if channel_info not in self.admin_channels:
                            self.admin_channels.append(channel_info)
                        
                        print(f"   👑 {entity.title}")
                        print(f"      @{getattr(entity, 'username', 'no_username')}")
                        print(f"      ID: {entity.id}")
                        print(f"      Права: {admin_rights}")
                        print()
            
            print(f"📊 Загалом каналів: {channels_found}")
            print(f"📊 З admin правами: {admin_found}")
            
        except Exception as e:
            print(f"❌ Помилка перевірки діалогів: {e}")
    
    async def check_admin_rights_in_channel(self, channel_entity):
        """Перевірка admin прав в конкретному каналі"""
        try:
            me = await self.client.get_me()
            
            # Отримуємо інформацію про участь в каналі
            participant = await self.client(GetParticipantRequest(
                channel=channel_entity,
                participant=me.id
            ))
            
            # Перевіряємо тип учасника
            if isinstance(participant.participant, ChannelParticipantCreator):
                return "creator"
            elif isinstance(participant.participant, ChannelParticipantAdmin):
                rights = participant.participant.admin_rights
                permissions = []
                
                if rights.change_info: permissions.append("change_info")
                if rights.post_messages: permissions.append("post_messages")
                if rights.edit_messages: permissions.append("edit_messages")
                if rights.delete_messages: permissions.append("delete_messages")
                if rights.ban_users: permissions.append("ban_users")
                if rights.invite_users: permissions.append("invite_users")
                if rights.pin_messages: permissions.append("pin_messages")
                if rights.add_admins: permissions.append("add_admins")
                if getattr(rights, 'manage_call', False): permissions.append("manage_call")
                
                return f"admin ({', '.join(permissions)})"
            else:
                return None
                
        except Exception as e:
            # Можливо userbot не є учасником або немає прав
            return None
    
    async def check_detailed_permissions(self):
        """Детальна перевірка прав для кожного admin каналу"""
        print("🔐 Детальна перевірка прав...")
        
        for channel_info in self.admin_channels:
            print(f"\n📺 {channel_info['title']}")
            print(f"   ID: {channel_info['id']}")
            print(f"   Тип: {channel_info['type']}")
            print(f"   Права: {channel_info['admin_rights']}")
            
            # Перевірка конкретних можливостей
            try:
                channel_entity = await self.client.get_entity(channel_info['id'])
                
                # Перевірка чи можемо створювати invite links
                can_create_links = await self.test_invite_link_creation(channel_entity)
                print(f"   🔗 Може створювати invite links: {'✅' if can_create_links else '❌'}")
                
                # Перевірка чи можемо отримувати учасників
                can_get_participants = await self.test_get_participants(channel_entity)
                print(f"   👥 Може отримувати учасників: {'✅' if can_get_participants else '❌'}")
                
                # Перевірка чи можемо отримувати статистику invite links
                can_get_invite_stats = await self.test_invite_stats(channel_entity)
                print(f"   📊 Може отримувати статистику links: {'✅' if can_get_invite_stats else '❌'}")
                
            except Exception as e:
                print(f"   ❌ Помилка перевірки прав: {e}")
    
    async def test_invite_link_creation(self, channel_entity):
        """Тест створення invite link"""
        try:
            from telethon.tl.functions.messages import ExportChatInviteRequest
            
            # Пробуємо створити тестовий invite link
            await self.client(ExportChatInviteRequest(
                peer=channel_entity,
                title="Test Link",
                expire_date=None,
                usage_limit=1,  # Обмежуємо 1 використанням
                request_needed=False
            ))
            return True
            
        except Exception:
            return False
    
    async def test_get_participants(self, channel_entity):
        """Тест отримання учасників"""
        try:
            from telethon.tl.functions.channels import GetParticipantsRequest
            from telethon.tl.types import ChannelParticipantsRecent
            
            await self.client(GetParticipantsRequest(
                channel=channel_entity,
                filter=ChannelParticipantsRecent(),
                offset=0,
                limit=1,  # Тільки 1 учасник для тесту
                hash=0
            ))
            return True
            
        except Exception:
            return False
    
    async def test_invite_stats(self, channel_entity):
        """Тест отримання статистики invite links"""
        try:
            from telethon.tl.functions.messages import GetExportedChatInvitesRequest
            
            await self.client(GetExportedChatInvitesRequest(
                peer=channel_entity,
                admin_id=None,
                limit=1,  # Тільки 1 link для тесту
                offset_date=None,
                offset_link=""
            ))
            return True
            
        except Exception:
            return False
    
    def print_summary(self):
        """Підсумок перевірки"""
        print("\n" + "=" * 50)
        print("📋 ПІДСУМОК ADMIN ПРАВ")
        print("=" * 50)
        
        if self.admin_channels:
            print(f"✅ Userbot має admin права в {len(self.admin_channels)} каналах:")
            
            for i, channel in enumerate(self.admin_channels, 1):
                print(f"\n{i}. {channel['title']}")
                print(f"   @{channel['username'] or 'no_username'}")
                print(f"   ID: {channel['id']}")
                print(f"   Права: {channel['admin_rights']}")
        else:
            print("❌ Userbot не має admin прав в жодному каналі!")
            print("💡 Додайте userbot як адміністратора каналу для повної функціональності")
        
        print(f"\n📊 Загальна статистика:")
        print(f"   Всього каналів в діалогах: {len(self.all_channels)}")
        print(f"   Каналів з admin правами: {len(self.admin_channels)}")
        
        if self.admin_channels:
            print(f"\n🎯 Рекомендований канал для роботи:")
            best_channel = max(self.admin_channels, key=lambda x: x['participants_count'] if isinstance(x['participants_count'], int) else 0)
            print(f"   📺 {best_channel['title']}")
            print(f"   @{best_channel['username'] or 'no_username'}")
            print(f"   ID: {best_channel['id']}")

async def main():
    """Запуск перевірки admin прав"""
    checker = AdminRightsChecker()
    await checker.check_all_admin_rights()

if __name__ == "__main__":
    print("🔍 Перевірка admin прав Telegram userbot")
    print("=" * 50)
    asyncio.run(main())