# manual_invite_test.py - Ручне тестування invite links
import asyncio
from telethon import TelegramClient
from telethon.tl.functions.messages import GetExportedChatInvitesRequest, GetChatInviteImportersRequest, CheckChatInviteRequest
from telethon.tl.functions.channels import GetParticipantsRequest
from telethon.tl.types import InputUserEmpty, ChannelParticipantsRecent
from datetime import datetime
from config import *

class ManualInviteTest:
    def __init__(self):
        self.client = TelegramClient('manual_test', API_ID, API_HASH)
        
    async def start(self):
        """Запуск тесту"""
        print("🔍 РУЧНЕ ТЕСТУВАННЯ INVITE LINKS")
        print("=" * 50)
        
        await self.client.start(phone=lambda: PHONE)
        me = await self.client.get_me()
        print(f"👤 Підключено: {me.first_name} (ID: {me.id})")
        
        # Інтерактивний вибір каналу
        await self.interactive_channel_selection()
        
        await self.client.disconnect()
    
    async def interactive_channel_selection(self):
        """Інтерактивний вибір каналу"""
        print(f"\n🔍 ПОШУК КАНАЛІВ ДЕ МИ АДМІН...")
        
        channels = []
        async for dialog in self.client.iter_dialogs():
            if dialog.is_channel and not dialog.is_group:
                try:
                    participant = await self.client.get_permissions(dialog.entity, 'me')
                    if participant.is_admin:
                        channels.append({
                            'id': dialog.entity.id,
                            'title': dialog.entity.title,
                            'participants': getattr(dialog.entity, 'participants_count', 0)
                        })
                except:
                    continue
        
        if not channels:
            print("❌ Не знайдено каналів де ви адмін")
            return
        
        print(f"\n📋 ДОСТУПНІ КАНАЛИ:")
        for i, channel in enumerate(channels, 1):
            print(f"   {i}. {channel['title']} - {channel['participants']} підписників")
        
        print(f"   0. Тестувати ВСІ канали")
        
        try:
            choice = input(f"\n👉 Виберіть канал (1-{len(channels)} або 0 для всіх): ").strip()
            
            if choice == '0':
                await self.test_all_channels_from_list(channels)
            else:
                choice_num = int(choice) - 1
                if 0 <= choice_num < len(channels):
                    selected = channels[choice_num]
                    print(f"\n✅ Вибрано: {selected['title']}")
                    await self.test_channel(selected['id'])
                else:
                    print("❌ Неправильний вибір")
                    
        except ValueError:
            print("❌ Введіть число")
        except KeyboardInterrupt:
            print("\n👋 Скасовано користувачем")
    
    async def test_all_channels_from_list(self, channels):
        """Тестуємо всі канали зі списку"""
        print(f"\n🔄 ТЕСТУВАННЯ {len(channels)} КАНАЛІВ...")
        
        for i, channel_info in enumerate(channels):
            print(f"\n{'='*60}")
            print(f"ТЕСТУЄМО КАНАЛ {i+1}/{len(channels)}: {channel_info['title']}")
            print(f"{'='*60}")
            
            await self.test_channel(channel_info['id'])
            
            if i < len(channels) - 1:
                print(f"\n⏳ Пауза 3 сек перед наступним каналом...")
                await asyncio.sleep(3)
    
    async def test_channel(self, channel_id):
        """Тестуємо конкретний канал"""
        try:
            print(f"\n📢 ТЕСТУЄМО КАНАЛ: {channel_id}")
            
            channel = await self.client.get_entity(channel_id)
            print(f"✅ Канал: {channel.title}")
            
            # 1. Отримуємо права в каналі
            await self.check_permissions(channel)
            
            # 2. Отримуємо всі invite links
            invite_links = await self.get_invite_links(channel)
            
            # 3. Тестуємо кожне посилання
            for i, link_info in enumerate(invite_links[:3]):  # Тестуємо перші 3
                print(f"\n🔗 ТЕСТУЄМО ПОСИЛАННЯ #{i+1}:")
                await self.test_invite_link(channel, link_info)
                
                if i < 2:  # Пауза між посиланнями
                    print("   ⏳ Пауза 3 сек...")
                    await asyncio.sleep(3)
            
        except Exception as e:
            print(f"❌ Помилка тесту каналу: {e}")
    
    async def check_permissions(self, channel):
        """Перевіряємо права в каналі"""
        try:
            print("\n👮 ПЕРЕВІРЯЄМО ПРАВА:")
            
            permissions = await self.client.get_permissions(channel, 'me')
            
            print(f"   • is_admin: {permissions.is_admin}")
            print(f"   • is_creator: {permissions.is_creator}")
            print(f"   • can_invite_users: {permissions.invite_users}")
            print(f"   • can_add_admins: {permissions.add_admins}")
            print(f"   • can_ban_users: {permissions.ban_users}")
            print(f"   • can_delete_messages: {permissions.delete_messages}")
            
            if not permissions.is_admin:
                print("   ⚠️ НЕ АДМІН! Це може блокувати доступ до статистики")
            
        except Exception as e:
            print(f"   ❌ Помилка перевірки прав: {e}")
    
    async def get_invite_links(self, channel):
        """Отримуємо всі invite links"""
        try:
            print("\n📎 ОТРИМУЄМО INVITE LINKS:")
            
            result = await self.client(GetExportedChatInvitesRequest(
                peer=channel,
                admin_id=await self.client.get_me(),
                limit=10
            ))
            
            links = []
            for i, invite in enumerate(result.invites):
                link_info = {
                    'link': invite.link,
                    'title': getattr(invite, 'title', 'Без назви'),
                    'usage': getattr(invite, 'usage', 0),
                    'date': invite.date,
                    'revoked': getattr(invite, 'revoked', False)
                }
                links.append(link_info)
                
                print(f"   {i+1}. {link_info['title']}")
                print(f"      🔗 {link_info['link']}")
                print(f"      📊 Використань: {link_info['usage']}")
                print(f"      📅 Створено: {link_info['date']}")
                print(f"      ❌ Відкликано: {link_info['revoked']}")
            
            print(f"\n✅ Знайдено {len(links)} посилань")
            return links
            
        except Exception as e:
            print(f"   ❌ Помилка отримання посилань: {e}")
            return []
    
    async def test_invite_link(self, channel, link_info):
        """Тестуємо конкретне invite link"""
        print(f"   📎 Посилання: {link_info['title']}")
        print(f"   🔗 URL: {link_info['link']}")
        
        # Метод 1: GetChatInviteImportersRequest
        await self.method1_importers(channel, link_info['link'])
        
        # Метод 2: CheckChatInviteRequest  
        await self.method2_check_invite(link_info['link'])
        
        # Метод 3: Аналіз через hash посилання
        await self.method3_analyze_hash(link_info['link'])
    
    async def method1_importers(self, channel, link):
        """Метод 1: GetChatInviteImportersRequest"""
        try:
            print(f"      🔍 Метод 1: GetChatInviteImportersRequest")
            
            result = await self.client(GetChatInviteImportersRequest(
                peer=channel,
                link=link,
                offset_date=datetime(2020, 1, 1),
                offset_user=InputUserEmpty(),
                limit=50
            ))
            
            importers_count = len(result.importers)
            print(f"      ✅ Знайдено {importers_count} importers")
            
            if importers_count > 0:
                print(f"      👥 Перші користувачі:")
                for i, importer in enumerate(result.importers[:3]):
                    try:
                        user = await self.client.get_entity(importer.user_id)
                        print(f"         {i+1}. {user.first_name} {user.last_name or ''} (@{user.username or 'no_username'})")
                        print(f"            📅 Приєднався: {importer.date}")
                    except:
                        print(f"         {i+1}. User ID: {importer.user_id} (не вдалося отримати дані)")
            else:
                print(f"      ⚠️ Немає importers для цього посилання")
                
        except Exception as e:
            print(f"      ❌ Помилка методу 1: {e}")
    
    async def method2_check_invite(self, link):
        """Метод 2: CheckChatInviteRequest"""
        try:
            print(f"      🔍 Метод 2: CheckChatInviteRequest")
            
            # Витягуємо hash з посилання
            if '+' in link:
                invite_hash = link.split('+')[1]
            else:
                invite_hash = link.split('/')[-1]
            
            result = await self.client(CheckChatInviteRequest(hash=invite_hash))
            
            print(f"      ✅ Інформація про посилання:")
            print(f"         📢 Чат: {getattr(result.chat, 'title', 'Unknown')}")
            print(f"         👥 Учасників: {getattr(result, 'participants_count', 'Unknown')}")
            
            if hasattr(result, 'participants'):
                print(f"      👤 Учасники (приклад):")
                for i, user in enumerate(result.participants[:3]):
                    print(f"         {i+1}. {user.first_name} {user.last_name or ''}")
                    
        except Exception as e:
            print(f"      ❌ Помилка методу 2: {e}")
    
    async def method3_analyze_hash(self, link):
        """Метод 3: Аналіз через hash"""
        try:
            print(f"      🔍 Метод 3: Аналіз hash посилання")
            
            if '+' in link:
                invite_hash = link.split('+')[1]
                print(f"         🔑 Hash: {invite_hash}")
                print(f"         📏 Довжина: {len(invite_hash)} символів")
                
                # Можна спробувати різні підходи з цим hash
                
        except Exception as e:
            print(f"      ❌ Помилка методу 3: {e}")

async def main():
    """Головна функція"""
    tester = ManualInviteTest()
    await tester.start()

if __name__ == "__main__":
    print("🚀 ЗАПУСК РУЧНОГО ТЕСТУ INVITE LINKS")
    print("Натисни Ctrl+C щоб зупинити")
    print()
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Тест зупинено користувачем")
    except Exception as e:
        print(f"\n❌ Критична помилка: {e}")
        import traceback
        traceback.print_exc()