# database_migration.py - v2.0
import sqlite3
import os
from config import DATABASE_PATH

def _add_column_if_missing(cursor, table: str, column: str, col_type: str, default=None):
    """Безпечно додає колонку якщо її немає"""
    cursor.execute(f"PRAGMA table_info({table})")
    existing = [row[1] for row in cursor.fetchall()]
    if column not in existing:
        default_clause = f" DEFAULT {default}" if default is not None else ""
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}{default_clause}")
        print(f"  + {table}.{column}")

def migrate_database():
    print("Database migration v2.0 started...")

    conn = sqlite3.connect(DATABASE_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    cursor = conn.cursor()

    # ── Таблиця users ────────────────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id         INTEGER PRIMARY KEY,
            username        TEXT    DEFAULT '',
            first_name      TEXT    DEFAULT '',
            last_name       TEXT    DEFAULT '',
            phone           TEXT    DEFAULT '',
            join_date       TEXT    NOT NULL,
            last_seen       TEXT    DEFAULT '',
            avatar_path     TEXT    DEFAULT '',
            is_premium      INTEGER DEFAULT 0,
            is_bot          INTEGER DEFAULT 0,
            invite_link     TEXT    DEFAULT '',
            is_admin        INTEGER DEFAULT 0,
            channel_id      INTEGER,
            emoji_status_id INTEGER
        )
    ''')

    # Нові колонки до існуючої таблиці users
    for col, typ, default in [
        ('is_admin',        'INTEGER', 0),
        ('channel_id',      'INTEGER', None),
        ('emoji_status_id', 'INTEGER', None),
    ]:
        _add_column_if_missing(cursor, 'users', col, typ, default)

    # ── Таблиця invite_links ─────────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS invite_links (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            link            TEXT    UNIQUE NOT NULL,
            title           TEXT    DEFAULT '',
            usage_count     INTEGER DEFAULT 0,
            usage_limit     INTEGER DEFAULT 0,
            created_date    TEXT    NOT NULL,
            expire_date     TEXT,
            is_active       INTEGER DEFAULT 1,
            creator_user_id INTEGER,
            users_in_db     INTEGER DEFAULT 0,
            channel_id      INTEGER
        )
    ''')

    for col, typ, default in [
        ('creator_user_id', 'INTEGER', None),
        ('users_in_db',     'INTEGER', 0),
        ('channel_id',      'INTEGER', None),
    ]:
        _add_column_if_missing(cursor, 'invite_links', col, typ, default)

    # ── Таблиця channels ─────────────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS channels (
            id                 INTEGER PRIMARY KEY,
            title              TEXT    NOT NULL,
            username           TEXT,
            participants_count INTEGER DEFAULT 0,
            is_private         INTEGER DEFAULT 1,
            is_admin           INTEGER DEFAULT 0,
            is_creator         INTEGER DEFAULT 0,
            sync_date          TEXT    NOT NULL,
            description        TEXT    DEFAULT '',
            stars_balance      INTEGER DEFAULT 0,
            linked_chat_id     INTEGER
        )
    ''')

    for col, typ, default in [
        ('description',    'TEXT',    "''"),
        ('stars_balance',  'INTEGER', 0),
        ('linked_chat_id', 'INTEGER', None),
    ]:
        _add_column_if_missing(cursor, 'channels', col, typ, default)

    # ── Таблиця media_cache ──────────────────────────────────────────────────
    # Відстежує що вже завантажено на диск
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS media_cache (
            id            TEXT    PRIMARY KEY,
            type          TEXT    NOT NULL,
            file_path     TEXT    NOT NULL,
            downloaded_at INTEGER NOT NULL,
            expires_at    INTEGER
        )
    ''')

    # ── Таблиця link_members ─────────────────────────────────────────────────
    # Зберігає зв'язок user → invite_link (окремо від users.invite_link)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS link_members (
            link_id     TEXT    NOT NULL,
            user_id     INTEGER NOT NULL,
            joined_date TEXT,
            PRIMARY KEY (link_id, user_id)
        )
    ''')

    # ── Таблиця admin_logs ───────────────────────────────────────────────────
    # Для recent actions (заповнює admin_log_parser.py)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin_logs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            channel_id  INTEGER,
            action_type TEXT,
            user_id     INTEGER,
            target_id   INTEGER,
            date        TEXT,
            data        TEXT
        )
    ''')

    # ── Індекси для швидких запитів ──────────────────────────────────────────
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_invite_link  ON users(invite_link)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_is_admin      ON users(is_admin)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_channel_id    ON users(channel_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_invite_links_active ON invite_links(is_active)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_admin_logs_date     ON admin_logs(date)")

    # ── Seed test admins (тільки якщо ENV виставлений) ───────────────────────
    seed = os.getenv("SEED_TEST_ADMINS", "0").strip().lower() in ("1", "true", "yes", "on")
    cursor.execute("SELECT COUNT(*) FROM users WHERE is_admin=1")
    admin_count = cursor.fetchone()[0]

    if admin_count == 0 and seed:
        print("  Seeding test admins...")
        test_admins = [
            (1, 'admin1', 'Lyubov',  '',             '', '2025-07-04 03:16', '', '', 0, 0, '', 1, None, None),
            (2, 'admin2', 'Sergey',  'Nikolaevich',  '', '2025-07-05 10:30', '', '', 0, 0, '', 1, None, None),
            (3, 'admin3', 'Elena',   '',             '', '2025-07-06 15:45', '', '', 0, 0, '', 1, None, None),
        ]
        for a in test_admins:
            cursor.execute('''
                INSERT OR REPLACE INTO users
                (user_id, username, first_name, last_name, phone, join_date,
                 last_seen, avatar_path, is_premium, is_bot, invite_link, is_admin,
                 channel_id, emoji_status_id)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ''', a)
    elif admin_count == 0:
        print("  Skipping test admins (SEED_TEST_ADMINS not set)")

    conn.commit()
    conn.close()
    print("Migration completed successfully ✓")

if __name__ == "__main__":
    migrate_database()