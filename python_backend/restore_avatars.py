import argparse
import asyncio
import glob
import os
import sqlite3
from typing import Optional

from telethon import TelegramClient

from config import API_HASH, API_ID, AVATARS_PATH, BASE_DIR, BOT_TOKEN, DATABASE_PATH, PHONE


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Restore missing Telegram profile photos in analytics.db",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Process all users instead of only those with an empty avatar_path.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Optional max number of users to process.",
    )
    parser.add_argument(
        "--force-download",
        action="store_true",
        help="Ignore existing avatar files on disk and download again.",
    )
    return parser.parse_args()


def get_target_users(process_all: bool, limit: int) -> list[sqlite3.Row]:
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = """
        SELECT user_id, first_name, last_name, username, avatar_path
        FROM users
    """
    params: list[object] = []

    if not process_all:
        query += " WHERE COALESCE(avatar_path, '') = ''"

    query += " ORDER BY COALESCE(is_admin, 0) DESC, join_date DESC"

    if limit > 0:
        query += " LIMIT ?"
        params.append(limit)

    rows = cursor.execute(query, params).fetchall()
    conn.close()
    return rows


def pick_existing_avatar(user_id: int) -> Optional[str]:
    patterns = [
        os.path.join(AVATARS_PATH, f"{user_id}.jpg"),
        os.path.join(AVATARS_PATH, f"{user_id}_*.jpg"),
    ]
    matches: list[str] = []
    for pattern in patterns:
        matches.extend(glob.glob(pattern))

    if not matches:
        return None

    matches.sort(key=os.path.getmtime, reverse=True)
    return os.path.basename(matches[0])


def update_avatar_path(user_id: int, avatar_filename: str) -> None:
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET avatar_path = ? WHERE user_id = ?",
        (avatar_filename, user_id),
    )
    conn.commit()
    conn.close()


def display_name(row: sqlite3.Row) -> str:
    full_name = f"{row['first_name'] or ''} {row['last_name'] or ''}".strip()
    if full_name:
        return full_name
    if row["username"]:
        return f"@{row['username']}"
    return f"user:{row['user_id']}"


async def restore_avatars(args: argparse.Namespace) -> int:
    os.makedirs(AVATARS_PATH, exist_ok=True)
    rows = get_target_users(args.all, args.limit)
    if not rows:
        print("No users matched the restore criteria.")
        return 0

    client = TelegramClient(os.path.join(BASE_DIR, "session"), API_ID, API_HASH)
    restored = 0
    reused = 0
    missing_photo = 0
    failed = 0

    try:
        if BOT_TOKEN:
            await client.start(bot_token=BOT_TOKEN)
        else:
            await client.start(phone=lambda: PHONE)

        total = len(rows)
        print(f"Processing {total} users...")

        for index, row in enumerate(rows, start=1):
            user_id = row["user_id"]
            name = display_name(row)
            print(f"[{index}/{total}] {name} ({user_id})")

            if not args.force_download:
                existing = pick_existing_avatar(user_id)
                if existing:
                    update_avatar_path(user_id, existing)
                    reused += 1
                    print(f"  reused existing file: {existing}")
                    continue

            try:
                entity = await client.get_entity(user_id)
            except Exception as exc:
                failed += 1
                print(f"  failed to resolve entity: {exc}")
                continue

            if not getattr(entity, "photo", None):
                missing_photo += 1
                print("  no Telegram profile photo")
                continue

            target_path = os.path.join(AVATARS_PATH, f"{user_id}.jpg")
            try:
                downloaded = await client.download_profile_photo(
                    entity,
                    file=target_path,
                    download_big=False,
                )
            except Exception as exc:
                failed += 1
                print(f"  download failed: {exc}")
                continue

            if not downloaded:
                missing_photo += 1
                print("  Telegram returned no photo file")
                continue

            avatar_filename = os.path.basename(target_path)
            update_avatar_path(user_id, avatar_filename)
            restored += 1
            print(f"  restored: {avatar_filename}")

    finally:
        await client.disconnect()

    print("")
    print(
        "Finished:"
        f" restored={restored}, reused={reused},"
        f" no_photo={missing_photo}, failed={failed}"
    )
    return 0 if (restored or reused or missing_photo or failed) else 1


def main() -> int:
    args = parse_args()
    return asyncio.run(restore_avatars(args))


if __name__ == "__main__":
    raise SystemExit(main())
