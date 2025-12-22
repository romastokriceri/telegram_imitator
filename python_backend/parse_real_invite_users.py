# parse_real_invite_users.py - ПОВНИЙ парсинг користувачів по запрошувальних посиланнях
# Підтримує кілька каналів, автоматичний INSERT нових користувачів, зберігає channel_id

import asyncio
import sqlite3
import sys
from datetime import datetime

from telethon import TelegramClient
from telethon.tl.functions.messages import GetExportedChatInvitesRequest, GetChatInviteImportersRequest
from telethon.tl.types import Channel, Chat

from config import API_ID, API_HASH, PHONE, DATABASE_PATH


async def main(channel_id_arg=None):
    """Головна функція: парсинг всіх admin-каналів або одного конкретного"""
    client = TelegramClient('session', API_ID, API_HASH)
    await client.start(phone=lambda: PHONE)

    try:
        me = await client.get_me()
        print(f"👤 Увійшли як: {me.first_name} (@{me.username or 'без юзернейму'})")
        print(f"🆔 Ваш ID: {me.id}\n")

        channels_to_parse = []

        # Якщо передано ID через аргумент — парсимо тільки його
        if channel_id_arg:
            try:
                channel_entity = await client.get_entity(int(channel_id_arg))
                channels_to_parse.append(channel_entity)
                print(f"🎯 Режим: парсинг одного каналу за ID {channel_id_arg}\n")
            except Exception as e:
                print(f"❌ Не вдалося знайти канал за ID {channel_id_arg}: {e}")
                return
        else:
            # Автоматичний пошук усіх каналів/груп, де ми адмін
            print("🔍 Пошук каналів та супергруп, де ви адмін...")
            async for dialog in client.iter_dialogs():
                if dialog.is_channel or dialog.is_group:
                    entity = dialog.entity
                    if not isinstance(entity, (Channel, Chat)):
                        continue
                    try:
                        perms = await client.get_permissions(entity, me)
                        if perms.is_admin or perms.is_creator:
                            channels_to_parse.append(entity)
                    except:
                        continue

            if not channels_to_parse:
                print("❌ Не знайдено жодного каналу/групи, де ви адмін.")
                print("💡 Створіть канал, додайте себе як адміна та запустіть скрипт знову.")
                return

            print(f"✅ Знайдено {len(channels_to_parse)} об'єктів для парсингу\n")

        # Послідовний парсинг кожного каналу
        for channel in channels_to_parse:
            await parse_single_channel(client, channel, me)

    finally:
        await client.disconnect()


async def parse_single_channel(client, channel, me):
    """Парсинг одного каналу: посилання → користувачі → БД"""
    channel_id = channel.id
    full_channel_id = -1000000000000 - channel_id if channel_id > 0 else channel_id  # коректний -100...
    if hasattr(channel, 'megagroup') and channel.megagroup:
        channel_type = "Супергрупа"
    elif hasattr(channel, 'broadcast') and channel.broadcast:
        channel_type = "Канал"
    else:
        channel_type = "Група/Канал"

    print("=" * 70)
    print(f"📢 Починаємо парсинг: {channel.title}")
    print(f"   Тип: {channel_type}")
    print(f"   ID: {full_channel_id}")
    print(f"   Username: @{channel.username}" if channel.username else "   Приватний")
    print("=" * 70)

    # Зберігаємо/оновлюємо канал у таблиці channels
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO channels 
        (id, title, username, participants_count, is_private, sync_date)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        full_channel_id,
        channel.title,
        channel.username or "",
        getattr(channel, 'participants_count', 0),
        1 if not channel.username else 0,
        datetime.now().isoformat()
    ))
    conn.commit()

    # Отримуємо всі експортовані посилання
    print("\n🔗 Завантаження запрошувальних посилань...")
    try:
        invites_result = await client(GetExportedChatInvitesRequest(
            peer=channel,
            admin_id=me,
            limit=100
        ))
    except Exception as e:
        print(f"❌ Помилка отримання посилань: {e}")
        conn.close()
        return

    invites = invites_result.invites
    if not invites:
        print("⚠️  Не знайдено жодного активного посилання.")
        conn.close()
        return

    print(f"✅ Знайдено {len(invites)} посилань\n")

    total_new = 0
    total_updated = 0

    for invite in invites:
        link = invite.link
        title = invite.title or "Без назви"
        revoked = getattr(invite, 'revoked', False)

        print(f"📎 Посилання: {title}")
        print(f"   URL: {link}")
        print(f"   Статус: {'❌ Відкликано' if revoked else '✅ Активне'}")

        # Зберігаємо/оновлюємо посилання в БД
        cursor.execute('''
            INSERT OR REPLACE INTO invite_links 
            (link, title, usage_count, usage_limit, created_date, is_active, creator_user_id, users_in_db)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0)
        ''', (
            link,
            title,
            getattr(invite, 'usage', 0),
            getattr(invite, 'usage_limit', None),
            invite.date.isoformat(),
            0 if revoked else 1,
            me.id
        ))

        # Парсимо користувачів по цьому посиланню
        link_new = 0
        link_updated = 0
        offset_user = None

        while True:
            try:
                importers_result = await client(GetChatInviteImportersRequest(
                    peer=channel,
                    link=link,
                    offset_user=offset_user,
                    limit=100
                ))

                if not importers_result.importers:
                    break

                for importer in importers_result.importers:
                    user = await client.get_entity(importer.user_id) if not importer.user else None
                    user_id = importer.user_id
                    join_date = importer.date.isoformat()

                    # Основні дані користувача
                    username = user.username if user and user.username else ""
                    first_name = user.first_name if user else ""
                    last_name = user.last_name if user and hasattr(user, 'last_name') and user.last_name else ""
                    phone = user.phone if user and user.phone else ""
                    is_premium = 1 if user and user.premium else 0
                    is_bot = 1 if user and user.bot else 0

                    # INSERT OR REPLACE — якщо є, оновить, якщо немає — створить
                    cursor.execute('''
                        INSERT OR REPLACE INTO users 
                        (user_id, username, first_name, last_name, phone, join_date, 
                         is_premium, is_bot, invite_link, channel_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        user_id,
                        username,
                        first_name,
                        last_name,
                        phone,
                        join_date,
                        is_premium,
                        is_bot,
                        link,
                        full_channel_id
                    ))

                    if cursor.rowcount == 1:  # нова вставка
                        link_new += 1
                        total_new += 1
                    else:  # оновлення
                        link_updated += 1
                        total_updated += 1

                # Пагінація
                if len(importers_result.importers) < 100:
                    break
                offset_user = importers_result.importers[-1].user_id
                await asyncio.sleep(1)  # проти флуда

            except Exception as e:
                print(f"   ⚠️ Помилка при отриманні користувачів: {e}")
                break

        print(f"   ➕ Нових: {link_new} | 🔄 Оновлено: {link_updated}")

        # Оновлюємо кількість користувачів по цьому посиланню
        cursor.execute('''
            UPDATE invite_links SET users_in_db = users_in_db + ? WHERE link = ?
        ''', (link_new + link_updated, link))

    conn.commit()
    conn.close()

    print(f"\n🎉 Канал «{channel.title}» завершено!")
    print(f"   Всього: +{total_new} нових, {total_updated} оновлено користувачів\n")


if __name__ == "__main__":
    # Використання:
    # python parse_real_invite_users.py          — всі admin-канали
    # python parse_real_invite_users.py -1001234567890   — тільки один канал
    target_id = sys.argv[1] if len(sys.argv) > 1 else None
    asyncio.run(main(target_id))