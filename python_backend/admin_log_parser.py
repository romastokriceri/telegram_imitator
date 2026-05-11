import argparse
import asyncio
import os
import sqlite3
import sys
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from telethon import TelegramClient
from telethon.errors import FloodWaitError
from telethon.tl.functions.channels import GetAdminLogRequest
from telethon.tl.functions.messages import (
    GetChatInviteImportersRequest,
    GetExportedChatInvitesRequest,
)
from telethon.tl.types import Channel, ChannelParticipantsAdmins, InputUserEmpty
from telethon.utils import get_display_name, get_input_user, get_peer_id

from config import API_HASH, API_ID, AVATARS_PATH, DATABASE_PATH, PHONE
from database_migration import migrate_database


def _configure_console_output() -> None:
    """Prevent Windows console encoding crashes on emoji or uncommon glyphs."""
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                try:
                    reconfigure(errors="replace")
                except Exception:
                    pass


_configure_console_output()


def _iso_utc(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.isoformat()


class LRUCache(OrderedDict):
    """Simple LRU cache with size limit."""
    def __init__(self, maxsize: int = 1000):
        super().__init__()
        self.maxsize = maxsize

    def __getitem__(self, key):
        value = super().__getitem__(key)
        self.move_to_end(key)
        return value

    def __setitem__(self, key, value):
        if key in self:
            self.move_to_end(key)
        super().__setitem__(key, value)
        if len(self) > self.maxsize:
            oldest = next(iter(self))
            del self[oldest]


class AdminLogParser:
    def __init__(self, avatar_dir: str = AVATARS_PATH) -> None:
        self.client = TelegramClient("session", API_ID, API_HASH)
        self._user_cache: LRUCache = LRUCache(maxsize=1000)
        self.avatar_dir = avatar_dir
        os.makedirs(self.avatar_dir, exist_ok=True)

    async def start(self) -> None:
        await self.client.start(phone=lambda: PHONE)

    async def stop(self) -> None:
        await self.client.disconnect()

    async def discover_admin_channels(self) -> List[Dict[str, Any]]:
        me = await self.client.get_me()
        channels: List[Dict[str, Any]] = []
        seen_ids = set()

        async for dialog in self.client.iter_dialogs():
            if not (dialog.is_channel or dialog.is_group):
                continue

            entity = dialog.entity
            if not isinstance(entity, Channel):
                continue
            if not (hasattr(entity, "megagroup") or hasattr(entity, "broadcast")):
                continue

            try:
                perms = await self.client.get_permissions(entity, me)
            except Exception:
                continue

            is_admin = bool(getattr(perms, "is_admin", False))
            is_creator = bool(getattr(perms, "is_creator", False))
            if not (is_admin or is_creator):
                continue

            channel_id = get_peer_id(entity)
            print(f"DEBUG: Found channel '{entity.title}' with ID: {channel_id}")
            if channel_id in seen_ids:
                continue

            seen_ids.add(channel_id)
            channels.append(
                {
                    "id": channel_id,
                    "title": getattr(entity, "title", str(channel_id)),
                    "username": getattr(entity, "username", None),
                    "participants_count": getattr(entity, "participants_count", 0),
                    "is_admin": int(is_admin),
                    "is_creator": int(is_creator),
                    "entity": entity,
                }
            )

        return channels

    async def resolve_channels(self, channel_arg: Optional[str]) -> List[Dict[str, Any]]:
        if not channel_arg:
            return await self.discover_admin_channels()

        ref: Any = channel_arg
        if channel_arg.lstrip("-").isdigit():
            channel_id = int(channel_arg)

            # If ID is positive without -100, add -100 prefix.
            if channel_id > 0:
                ref = f"-100{channel_id}"
            elif not str(channel_id).startswith("-100"):
                # Convert -2797005982 -> -1002797005982
                ref = f"-100{abs(channel_id)}"
            else:
                ref = channel_id

        try:
            entity = await self.client.get_entity(ref)
        except ValueError as e:
            from telethon.tl.types import PeerChannel

            clean_id = abs(int(str(ref).replace("-100", "")))
            try:
                entity = await self.client.get_entity(PeerChannel(clean_id))
            except Exception:
                raise RuntimeError(
                    f"Failed to resolve channel {channel_arg}. "
                    f"Try format: -100{clean_id} or use @username or invite link"
                ) from e

        if not isinstance(entity, Channel) or not (
            hasattr(entity, "megagroup") or hasattr(entity, "broadcast")
        ):
            raise RuntimeError("Selected entity is not a channel/supergroup.")

        me = await self.client.get_me()
        perms = await self.client.get_permissions(entity, me)
        is_admin = bool(getattr(perms, "is_admin", False))
        is_creator = bool(getattr(perms, "is_creator", False))

        if not (is_admin or is_creator):
            raise RuntimeError("Current account is not admin/creator in selected channel.")

        return [
            {
                "id": get_peer_id(entity),
                "title": getattr(entity, "title", str(ref)),
                "username": getattr(entity, "username", None),
                "participants_count": getattr(entity, "participants_count", 0),
                "is_admin": int(is_admin),
                "is_creator": int(is_creator),
                "entity": entity,
            }
        ]

    @staticmethod
    def _table_columns(conn: sqlite3.Connection, table_name: str) -> set:
        rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
        return {row[1] for row in rows}

    @staticmethod
    def _insert_or_replace(cursor: sqlite3.Cursor, table: str, payload: Dict[str, Any]) -> None:
        keys = list(payload.keys())
        cols = ", ".join(keys)
        placeholders = ", ".join(["?"] * len(keys))
        cursor.execute(
            f"INSERT OR REPLACE INTO {table} ({cols}) VALUES ({placeholders})",
            tuple(payload[k] for k in keys),
        )

    @staticmethod
    def _update_by_id(
        cursor: sqlite3.Cursor,
        table: str,
        id_col: str,
        id_val: Any,
        payload: Dict[str, Any],
    ) -> None:
        if not payload:
            return
        keys = list(payload.keys())
        set_sql = ", ".join([f"{k} = ?" for k in keys])
        cursor.execute(
            f"UPDATE {table} SET {set_sql} WHERE {id_col} = ?",
            tuple(payload[k] for k in keys) + (id_val,),
        )

    def _upsert_channel_row(
        self,
        cursor: sqlite3.Cursor,
        columns: set,
        channel: Dict[str, Any],
    ) -> None:
        payload = {
            "id": channel["id"],
            "title": channel["title"],
            "username": channel["username"] or "",
            "participants_count": channel["participants_count"] or 0,
            "is_private": 0 if channel["username"] else 1,
            "is_admin": channel.get("is_admin", 0),
            "is_creator": channel.get("is_creator", 0),
            "sync_date": _iso_utc(datetime.now(timezone.utc)),
        }
        payload = {k: v for k, v in payload.items() if k in columns}
        self._insert_or_replace(cursor, "channels", payload)

    def _upsert_invite_link(
        self,
        cursor: sqlite3.Cursor,
        columns: set,
        link: str,
        channel_id: int,
        creator_user_id: Optional[int],
        title: str = "",
        usage_count: Optional[int] = None,
        usage_limit: Optional[int] = None,
        created_date: Optional[str] = None,
        expire_date: Optional[str] = None,
        is_active: Optional[int] = 1,
    ) -> None:
        existing = cursor.execute(
            "SELECT id FROM invite_links WHERE link = ?",
            (link,),
        ).fetchone()

        if created_date is None:
            created_date = _iso_utc(datetime.now(timezone.utc))

        base_payload = {
            "link": link,
            "title": title or "",
            "usage_count": 0 if usage_count is None else usage_count,
            "usage_limit": 0 if usage_limit is None else usage_limit,
            "created_date": created_date,
            "expire_date": expire_date,
            "is_active": 1 if is_active is None else int(bool(is_active)),
            "creator_user_id": creator_user_id,
            "channel_id": channel_id,
        }
        payload = {k: v for k, v in base_payload.items() if k in columns}

        if existing:
            # При UPDATE зберігаємо created_date але оновлюємо usage_count
            payload.pop("created_date", None)
            # usage_count=0 може означати "не відомо" — оновлюємо тільки якщо > 0
            if payload.get("usage_count", 0) == 0:
                payload.pop("usage_count", None)
            self._update_by_id(cursor, "invite_links", "link", link, payload)
        else:
            self._insert_or_replace(cursor, "invite_links", payload)

    def _upsert_user(
        self,
        cursor: sqlite3.Cursor,
        columns: set,
        user_payload: Dict[str, Any],
    ) -> None:
        user_id = user_payload["user_id"]
        existing = cursor.execute(
            "SELECT user_id FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()

        now_iso = _iso_utc(datetime.now(timezone.utc))
        provided_fields = set(user_payload.keys())
        base_payload = {
            "user_id": user_id,
            "username": user_payload.get("username", ""),
            "first_name": user_payload.get("first_name", ""),
            "last_name": user_payload.get("last_name", ""),
            "phone": user_payload.get("phone", ""),
            "join_date": user_payload.get("join_date", now_iso),
            "last_seen": user_payload.get("last_seen", ""),
            "avatar_path": user_payload.get("avatar_path", ""),
            "is_premium": int(bool(user_payload.get("is_premium", 0))),
            "is_bot": int(bool(user_payload.get("is_bot", 0))),
            "invite_link": user_payload.get("invite_link", ""),
            "is_admin": int(bool(user_payload.get("is_admin", 0))),
            "channel_id": user_payload.get("channel_id"),
            "emoji_status_id": user_payload.get("emoji_status_id"),
        }
        payload = {k: v for k, v in base_payload.items() if k in columns}

        if existing:
            payload.pop("join_date", None)
            payload.pop("user_id", None)
            if not payload.get("avatar_path"):
                payload.pop("avatar_path", None)
            if "invite_link" not in provided_fields:
                payload.pop("invite_link", None)
            if "is_admin" not in provided_fields:
                payload.pop("is_admin", None)
            if not payload:
                return
            self._update_by_id(cursor, "users", "user_id", user_id, payload)
        else:
            self._insert_or_replace(cursor, "users", payload)

    async def parse_admins(
        self,
        channels: List[Dict[str, Any]],
        limit: int = 0,
    ) -> Dict[str, int]:
        conn = sqlite3.connect(DATABASE_PATH)
        users_cols = self._table_columns(conn, "users")
        channels_cols = self._table_columns(conn, "channels")
        cursor = conn.cursor()

        admin_ids = set()

        try:
            for channel in channels:
                self._upsert_channel_row(cursor, channels_cols, channel)
                conn.commit()

                print(f"\n[ADMINS] {channel['title']} ({channel['id']})")
                channel_admins = 0

                try:
                    iter_limit = None if limit <= 0 else limit
                    async for user in self.client.iter_participants(
                        channel["entity"],
                        filter=ChannelParticipantsAdmins(),
                        limit=iter_limit,
                    ):
                        user_id = getattr(user, "id", None)
                        if not user_id:
                            continue

                        avatar_path = await self._download_avatar(user, user_id)
                        last_seen = self._extract_last_seen(user)
                        if not last_seen:
                            last_seen = _iso_utc(datetime.now(timezone.utc))

                        payload = {
                            "user_id": user_id,
                            "username": getattr(user, "username", "") or "",
                            "first_name": getattr(user, "first_name", "") or "",
                            "last_name": getattr(user, "last_name", "") or "",
                            "phone": getattr(user, "phone", "") or "",
                            "join_date": _iso_utc(datetime.now(timezone.utc)),
                            "last_seen": last_seen,
                            "avatar_path": avatar_path,
                            "is_premium": int(bool(getattr(user, "premium", False))),
                            "is_bot": int(bool(getattr(user, "bot", False))),
                            "is_admin": 1,
                            "channel_id": channel["id"],
                        }
                        self._upsert_user(cursor, users_cols, payload)
                        admin_ids.add(user_id)
                        channel_admins += 1

                    conn.commit()
                    print(f"  admins synced: {channel_admins}")
                except FloodWaitError as e:
                    wait_for = int(e.seconds) + 2
                    print(f"  FloodWait while loading admins: sleeping {wait_for}s")
                    await asyncio.sleep(wait_for)
                except Exception as e:
                    print(f"  ERROR: failed to load admins: {e}")

            if not admin_ids:
                print("No admins discovered; existing admin flags left unchanged.")

        finally:
            conn.close()

        return {"admins": len(admin_ids)}

    async def _load_user(self, user_id: Optional[int], users_map: Dict[int, Any]) -> Optional[Any]:
        if not user_id:
            return None
        if user_id in users_map:
            return users_map[user_id]
        if user_id in self._user_cache:
            return self._user_cache[user_id]

        try:
            user = await self.client.get_entity(user_id)
            self._user_cache[user_id] = user
            return user
        except Exception:
            return None

    async def _download_avatar(self, user: Any, user_id: int) -> str:
        """Download user avatar and return file path (or empty string)."""
        if not user:
            return ""
        try:
            avatar_path = os.path.join(self.avatar_dir, f"{user_id}.jpg")
            avatar_filename = os.path.basename(avatar_path)
            if os.path.exists(avatar_path):
                return avatar_filename
            downloaded = await self.client.download_profile_photo(
                user,
                file=avatar_path,
                download_big=False,
            )
            return avatar_filename if downloaded else ""
        except Exception:
            return ""

    @staticmethod
    def _extract_last_seen(user: Any) -> str:
        """Extract normalized last-seen value from Telegram user status."""
        if not user:
            return ""
        status = getattr(user, "status", None)
        if not status:
            return ""

        status_name = status.__class__.__name__
        if "Online" in status_name:
            expires = getattr(status, "expires", None)
            if isinstance(expires, (int, float)):
                try:
                    return _iso_utc(datetime.fromtimestamp(expires, tz=timezone.utc))
                except Exception:
                    return ""

        if "Offline" in status_name:
            was_online = getattr(status, "was_online", None)
            if isinstance(was_online, datetime):
                try:
                    return _iso_utc(was_online)
                except Exception:
                    return ""

        if "Recently" in status_name:
            return "recently"
        if "LastWeek" in status_name:
            return "last_week"
        if "LastMonth" in status_name:
            return "last_month"

        # Fallback for real objects without clear status class matching.
        expires = getattr(status, "expires", None)
        if isinstance(expires, (int, float)):
            try:
                return _iso_utc(datetime.fromtimestamp(expires, tz=timezone.utc))
            except Exception:
                return ""
        was_online = getattr(status, "was_online", None)
        if isinstance(was_online, datetime):
            try:
                return _iso_utc(was_online)
            except Exception:
                return ""
        return ""

    @staticmethod
    def _extract_invite_link(action: Any) -> Optional[str]:
        if hasattr(action, "invite") and action.invite is not None:
            invite = action.invite
            if hasattr(invite, "link") and invite.link:
                return invite.link
        if hasattr(action, "link") and action.link:
            return action.link
        return None

    @staticmethod
    def _extract_target_user_id(action: Any, fallback_user_id: Optional[int]) -> Optional[int]:
        for attr in ("participant", "new_participant", "prev_participant"):
            participant = getattr(action, attr, None)
            if participant is None:
                continue
            candidate = getattr(participant, "user_id", None)
            if isinstance(candidate, int):
                return candidate

        user_id = getattr(action, "user_id", None)
        if isinstance(user_id, int):
            return user_id

        if isinstance(fallback_user_id, int):
            return fallback_user_id

        return None

    @staticmethod
    def _event_kind(action_name: str) -> str:
        if "join" in action_name:
            return "join"
        if "invite" in action_name:
            return "invite"
        if "leave" in action_name:
            return "leave"
        return "other"

    async def parse_event_logs(
        self,
        channels: List[Dict[str, Any]],
        hours_back: int = 48,
        page_limit: int = 100,
    ) -> Dict[str, int]:
        conn = sqlite3.connect(DATABASE_PATH)
        users_cols = self._table_columns(conn, "users")
        links_cols = self._table_columns(conn, "invite_links")
        channels_cols = self._table_columns(conn, "channels")
        cursor = conn.cursor()

        processed_events = 0
        affected_users = 0
        since = datetime.now(timezone.utc) - timedelta(hours=hours_back)

        try:
            for channel in channels:
                self._upsert_channel_row(cursor, channels_cols, channel)
                conn.commit()

                max_id = 0
                stop_channel = False

                print(f"\n[EVENT-LOGS] {channel['title']} ({channel['id']})")
                while True:
                    try:
                        result = await self.client(
                            GetAdminLogRequest(
                                channel=channel["entity"],
                                q="",
                                events_filter=None,
                                admins=[],
                                max_id=max_id,
                                min_id=0,
                                limit=page_limit,
                            )
                        )
                    except FloodWaitError as e:
                        wait_for = int(e.seconds) + 2
                        print(f"FloodWait: sleeping {wait_for}s")
                        await asyncio.sleep(wait_for)
                        continue
                    except Exception as e:
                        print(f"  failed to read admin log: {e}")
                        break

                    events = result.events or []
                    if not events:
                        break

                    users_map = {u.id: u for u in (result.users or [])}

                    for event in events:
                        event_dt = event.date
                        if event_dt.tzinfo is None:
                            event_dt = event_dt.replace(tzinfo=timezone.utc)
                        else:
                            event_dt = event_dt.astimezone(timezone.utc)

                        if event_dt < since:
                            stop_channel = True
                            break

                        action_name = event.action.__class__.__name__.lower()
                        if not any(key in action_name for key in ("join", "invite", "leave")):
                            continue

                        target_user_id = self._extract_target_user_id(event.action, event.user_id)
                        user = await self._load_user(target_user_id, users_map)
                        invite_link = self._extract_invite_link(event.action)
                        kind = self._event_kind(action_name)

                        if invite_link:
                            self._upsert_invite_link(
                                cursor=cursor,
                                columns=links_cols,
                                link=invite_link,
                                channel_id=channel["id"],
                                creator_user_id=event.user_id,
                                title="",
                                created_date=_iso_utc(event_dt),
                                is_active=1,
                            )

                        if target_user_id:
                            payload = {
                                "user_id": target_user_id,
                                "username": getattr(user, "username", "") if user else "",
                                "first_name": getattr(user, "first_name", "") if user else "",
                                "last_name": getattr(user, "last_name", "") if user else "",
                                "phone": getattr(user, "phone", "") if user else "",
                                "join_date": _iso_utc(event_dt),
                                "last_seen": _iso_utc(event_dt),
                                "is_premium": int(bool(getattr(user, "premium", False))) if user else 0,
                                "is_bot": int(bool(getattr(user, "bot", False))) if user else 0,
                                "invite_link": invite_link or "",
                                "channel_id": channel["id"],
                            }
                            self._upsert_user(cursor, users_cols, payload)
                            affected_users += 1

                        processed_events += 1
                        actor = users_map.get(event.user_id)
                        actor_name = get_display_name(actor) if actor else str(event.user_id)
                        print(
                            f"  {kind:<6} | event_id={event.id} | actor={actor_name} "
                            f"| user_id={target_user_id or '-'} | link={invite_link or '-'}"
                        )

                    conn.commit()

                    if stop_channel:
                        break

                    if len(events) < page_limit:
                        break

                    next_max = events[-1].id - 1
                    if next_max <= 0 or next_max == max_id:
                        break
                    max_id = next_max

        finally:
            conn.close()

        return {"events": processed_events, "users": affected_users}

    async def parse_importers(
        self,
        channels: List[Dict[str, Any]],
        page_limit: int = 100,
    ) -> Dict[str, int]:
        conn = sqlite3.connect(DATABASE_PATH)
        users_cols = self._table_columns(conn, "users")
        links_cols = self._table_columns(conn, "invite_links")
        channels_cols = self._table_columns(conn, "channels")
        cursor = conn.cursor()

        total_links = 0
        total_users = 0
        me = await self.client.get_me()

        try:
            for channel in channels:
                self._upsert_channel_row(cursor, channels_cols, channel)
                conn.commit()

                print(f"\n[IMPORTERS] {channel['title']} ({channel['id']})")

                try:
                    invites_result = await self.client(
                        GetExportedChatInvitesRequest(
                            peer=channel["entity"],
                            admin_id=me,
                            limit=page_limit,
                        )
                    )
                except Exception as e:
                    print(f"  failed to load invite links: {e}")
                    continue

                invites = invites_result.invites or []
                if not invites:
                    print("  no invite links")
                    continue

                total_links += len(invites)
                for invite in invites:
                    link = invite.link
                    # Telegram іноді повертає обрізані посилання типу "https://t.me/+ZuCC4SnW..."
                    # Такі посилання непридатні для GetChatInviteImportersRequest — пропускаємо
                    if not link or "..." in link:
                        print(f"  skipping truncated link: {link}")
                        continue

                    usage = getattr(invite, "usage", None)
                    if usage is None:
                        usage = getattr(invite, "participants_count", 0) or 0
                    usage = usage or 0

                    self._upsert_invite_link(
                        cursor=cursor,
                        columns=links_cols,
                        link=link,
                        channel_id=channel["id"],
                        creator_user_id=getattr(invite, "admin_id", me.id),
                        title=getattr(invite, "title", "") or "",
                        usage_count=usage,
                        usage_limit=getattr(invite, "usage_limit", 0) or 0,
                        created_date=_iso_utc(invite.date),
                        expire_date=_iso_utc(invite.expire_date) if getattr(invite, "expire_date", None) else None,
                        is_active=0 if getattr(invite, "revoked", False) else 1,
                    )

                    offset_user = InputUserEmpty()
                    offset_date = None
                    link_users = 0
                    while True:
                        try:
                            request_kwargs = {
                                "peer": channel["entity"],
                                "offset_date": offset_date,
                                "offset_user": offset_user,
                                "link": link,
                                "limit": page_limit,
                            }

                            importers_result = await self.client(
                                GetChatInviteImportersRequest(**request_kwargs)
                            )
                        except FloodWaitError as e:
                            wait_for = int(e.seconds) + 2
                            print(f"  FloodWait: sleeping {wait_for}s")
                            await asyncio.sleep(wait_for)
                            continue
                        except Exception as e:
                            print(f"  failed importers for link {link}: {e}")
                            break

                        importers = importers_result.importers or []
                        if not importers:
                            break

                        for importer in importers:
                            user_id = importer.user_id
                            user = getattr(importer, 'user', None) or await self._load_user(user_id, {})
                            join_dt = importer.date
                            if join_dt.tzinfo is None:
                                join_dt = join_dt.replace(tzinfo=timezone.utc)
                            else:
                                join_dt = join_dt.astimezone(timezone.utc)

                            # Витягуємо emoji_status_id якщо є
                            emoji_status_id = None
                            if user:
                                es = getattr(user, "emoji_status", None)
                                if es:
                                    emoji_status_id = getattr(es, "document_id", None)

                            payload = {
                                "user_id": user_id,
                                "username": getattr(user, "username", "") if user else "",
                                "first_name": getattr(user, "first_name", "") if user else "",
                                "last_name": getattr(user, "last_name", "") if user else "",
                                "phone": getattr(user, "phone", "") if user else "",
                                "join_date": _iso_utc(join_dt),
                                "last_seen": _iso_utc(join_dt),
                                "is_premium": int(bool(getattr(user, "premium", False))) if user else 0,
                                "is_bot": int(bool(getattr(user, "bot", False))) if user else 0,
                                "invite_link": link,
                                "channel_id": channel["id"],
                                "emoji_status_id": emoji_status_id,
                            }
                            self._upsert_user(cursor, users_cols, payload)
                            link_users += 1
                            total_users += 1

                        conn.commit()

                        if len(importers) < page_limit:
                            break

                        last_importer = importers[-1]
                        offset_date = getattr(last_importer, "date", None)
                        offset_user_candidate = getattr(last_importer, "user", None)
                        if offset_user_candidate is None:
                            # Fallback: resolve user entity when importer.user is absent.
                            offset_user_candidate = await self._load_user(last_importer.user_id, {})
                        try:
                            offset_user = get_input_user(offset_user_candidate)
                        except (TypeError, ValueError):
                            # Keep parser robust when Telegram omits user details.
                            offset_user = InputUserEmpty()
                        await asyncio.sleep(1)

                    cursor.execute(
                        """
                        UPDATE invite_links
                        SET users_in_db = (
                            SELECT COUNT(*)
                            FROM users
                            WHERE users.invite_link = invite_links.link
                        )
                        WHERE link = ?
                        """,
                        (link,),
                    )
                    conn.commit()
                    print(f"  link users synced: {link_users} | {link}")

        finally:
            conn.close()

        return {"links": total_links, "users": total_users}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Unified Telegram admin/event log utility",
    )
    sub = parser.add_subparsers(dest="utility", required=True)

    p_channels = sub.add_parser("channels", help="List channels where account is admin")
    p_channels.add_argument("--channel", help="Optional channel id/username")

    p_event = sub.add_parser("event-logs", help="Parse admin event logs via MTProto")
    p_event.add_argument("--channel", help="Single channel id/username")
    p_event.add_argument("--hours", type=int, default=48, help="How far back to read logs")
    p_event.add_argument("--page-limit", type=int, default=100, help="Events per request")

    p_importers = sub.add_parser("importers", help="Parse users by invite importers")
    p_importers.add_argument("--channel", help="Single channel id/username")
    p_importers.add_argument("--page-limit", type=int, default=100, help="Rows per request")

    p_admins = sub.add_parser("admins", help="Sync real admins from channel participants")
    p_admins.add_argument("--channel", help="Single channel id/username")
    p_admins.add_argument("--limit", type=int, default=0, help="Max admins per channel (0 = all)")

    p_full = sub.add_parser("full", help="Run event-logs and importers sequentially")
    p_full.add_argument("--channel", help="Single channel id/username")
    p_full.add_argument("--hours", type=int, default=48, help="How far back to read logs")
    p_full.add_argument("--page-limit", type=int, default=100, help="Rows per request")

    return parser


async def async_main(args: argparse.Namespace) -> int:
    migrate_database()

    parser = AdminLogParser()
    await parser.start()
    try:
        channels = await parser.resolve_channels(getattr(args, "channel", None))
        if not channels:
            print("No admin channels found.")
            return 1

        if args.utility == "channels":
            print(f"Found {len(channels)} admin channels:")
            for idx, channel in enumerate(channels, start=1):
                username = f"@{channel['username']}" if channel["username"] else "private"
                role = "creator" if channel["is_creator"] else "admin"
                print(f"{idx}. {channel['title']} | {channel['id']} | {username} | {role}")
            return 0

        if args.utility == "event-logs":
            result = await parser.parse_event_logs(
                channels=channels,
                hours_back=args.hours,
                page_limit=args.page_limit,
            )
            print(f"\nDone: events={result['events']} users_written={result['users']}")
            return 0

        if args.utility == "importers":
            result = await parser.parse_importers(
                channels=channels,
                page_limit=args.page_limit,
            )
            print(f"\nDone: links={result['links']} users_written={result['users']}")
            return 0

        if args.utility == "admins":
            result = await parser.parse_admins(
                channels=channels,
                limit=args.limit,
            )
            print(f"\nDone: admins_synced={result['admins']}")
            return 0

        if args.utility == "full":
            admins_result = await parser.parse_admins(
                channels=channels,
                limit=0,
            )
            logs_result = await parser.parse_event_logs(
                channels=channels,
                hours_back=args.hours,
                page_limit=args.page_limit,
            )
            importers_result = await parser.parse_importers(
                channels=channels,
                page_limit=args.page_limit,
            )
            print(
                "\nDone: "
                f"admins={admins_result['admins']} "
                f"events={logs_result['events']} "
                f"event_users={logs_result['users']} "
                f"links={importers_result['links']} "
                f"importer_users={importers_result['users']}"
            )
            return 0

        print(f"Unknown utility: {args.utility}")
        return 1
    finally:
        await parser.stop()


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return asyncio.run(async_main(args))


if __name__ == "__main__":
    raise SystemExit(main())