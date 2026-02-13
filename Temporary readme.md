# Web-парсери (не працюють)
python_backend/Archive/
  ├── ultimate_parser.py
  ├── fixed_ultimate_parser.py
  ├── improved_web_parser.py
  ├── combined_parser.py
  ├── parse_real_invite_users.py
  ├── parse_real_users.py
  ├── real_telegram_parser.py
  ├── telegram_parser.py
  ├── web_invite_parser.py
  ├── Auto-Learning Telegram Parser.py
  ├── recent_events_parser.py

# Діагностичні скрипти
  ├── check_admin_rights.py
  ├── check_avatars.py
  ├── check_sync_results.py
  ├── diagnostic_script.py
  ├── filter_real_links.py
  ├── find_my_channel.py
  ├── find_private_channel.py
  ├── get_all_admins_links.py
  ├── get_userbot_id.py
  ├── quick_assign_users.py
  ├── quick_channel_info.py
  ├── show_all_links.py
  ├── safe_sync.py
  
# Старі файли
  ├── database_init.py (замість нього database_migration.py)
  ├── telegram_userbot.py (старий)
  ├── full_monitoring_system.py

# Старі сесії
  ├── admin_check_session.session
  ├── admin_parser_session.session
  ├── bot_session.session
  ├── check_specific.session
  ├── session.session
  ├── telegram_session.session

# Файли експериментів
  ├── admin_channels.json
  ├── bot_user_id.txt
  ├── browser_cookies.json
  ├── current_selectors.json
  ├── *.log файли

# Папки для web-парсингу
  ├── telegram_chrome_profile/
  ├── telegram_session/
  ├── telegram_web_session/
  └── macros/
```

**Залишити (робочі файли):**
```
python_backend/
  ├── config.py                    # Конфігурація
  ├── database_migration.py        # Міграція БД
  ├── flask_api.py                 # API сервер
  ├── telegram_sync.py             # Синхронізація Telegram
  ├── assign_users_to_links.py     # Розподіл користувачів
  ├── get_my_channels.py           # Список каналів (новий)
  ├── requirements.txt             # Залежності
  ├── userbot_session.session      # Сесія Telethon
  ├── analytics.db                 # База даних
  ├── invite_analytics.db          # База (якщо використовується)
  └── static/avatars/              # Аватарки
```

---

**ЛАНЦЮЖОК ДІЙ від run.py:**
```
┌─────────────────────────────────────────────────────┐
│              python run.py                          │
└──────────────────┬──────────────────────────────────┘
                   │
        ┌──────────▼──────────┐
        │ КРОК 1: База даних   |
        │ database_migration.py│
        │ ✓ Створює таблиці   │
        │ ✓ Міграції схеми    │
        └──────────┬──────────┘
                   │
        ┌──────────▼─────────────────┐
        │ КРОК 2: Список каналів     │
        │ get_my_channels.py (опц.)  │
        │ ✓ Отримує admin канали     │
        │ ✓ Зберігає в JSON          │
        │ ✓ Виводить CHANNELS_LIST   │
        └──────────┬─────────────────┘
                   │
        ┌──────────▼────────────────────┐
        │ КРОК 3: Синхронізація         │
        │ telegram_sync.py (опц.)       │
        │ ✓ Синхронізує канали          │
        │ ✓ Синхронізує invite links    │
        │ ✓ НЕ збирає користувачів*     │
        └──────────┬────────────────────┘
                   │
                   │ *Користувачі збираються окремо
                   │  через assign_users_to_links.py
                   │
        ┌──────────▼──────────────┐
        │ КРОК 4: Flask API       │
        │ flask_api.py (фон)      │
        │ ✓ Запускається у фоні   │
        │ ✓ Порт 8000             │
        │ ✓ Endpoints для Flutter │
        └──────────┬──────────────┘
                   │
        ┌──────────▼───────────────┐
        │ КРОК 5: Flutter App      │
        │ telegram_channel_analytics.exe│
        │ ✓ UI для аналітики       │
        │ ✓ Підключення до API    │
        │ ✓ Відображення даних    │
        └──────────────────────────┘
```

**Детальна робоча схема:**
```
ПЕРШИЙ ЗАПУСК:
1. python run.py
   ↓
2. База даних (auto)
   ↓
3. get_my_channels.py (y)  → my_admin_channels.json
   ↓
4. telegram_sync.py (y)    → invite links в БД
   ↓
5. Flask API (auto)        → http://127.0.0.1:8000
   ↓
6. Flutter App (auto)      → Відкривається вікно

НАСТУПНІ ЗАПУСКИ:
1. python run.py
   ↓
2. База даних (auto)
   ↓
3. get_my_channels (n)     → Пропустити
   ↓
4. telegram_sync (n/y)     → Оновити дані якщо треба
   ↓
5. Flask API + Flutter