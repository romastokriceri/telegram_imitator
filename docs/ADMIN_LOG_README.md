# Admin Log Parser - Документація

## 📋 Опис

Система для парсингу Admin Log (Recent Events) Telegram каналів через MTProto API. Збирає повну інформацію про користувачів, які зайшли в канал, включаючи запрошувальні посилання.

## 🎯 Що збирається

Для кожного користувача:
- ✅ Ім'я (first_name, last_name)
- ✅ Username (@username)
- ✅ Фото профілю (аватар)
- ✅ Час входу (join_date)
- ✅ Час останньої активності (last_seen)
- ✅ Запрошувальне посилання (invite_link)
- ✅ Статус premium (is_premium)
- ✅ ID каналу (channel_id)

## 📁 Файли проєкту

### Основні файли:
1. **admin_log_parser.py** - Головний парсер Admin Log
2. **test_admin_log.py** - Діагностичний скрипт для тестування
3. **parse_real_invite_users.py** - *(існуючий)* Парсер через GetChatInviteImportersRequest

### Структура БД:
- **database_migration.py** - Створення таблиць (вже існує)
- **config.py** - Налаштування API (вже існує)

## 🚀 Використання

### 1. Базовий запуск (всі канали, 48 годин)
```bash
python admin_log_parser.py
```

### 2. Конкретний канал
```bash
python admin_log_parser.py --channel -1001234567890
```

### 3. Задати період часу
```bash
python admin_log_parser.py --hours 24
```

### 4. Комбінація параметрів
```bash
python admin_log_parser.py --channel -1001234567890 --hours 72
```

### 5. Діагностика (тестування)
```bash
python test_admin_log.py
```

## 📊 Приклад виводу

```
👤 Увійшли як: Ваше Ім'я (@your_username)
🆔 Ваш ID: 123456789

🔍 Пошук каналів та супергруп, де ви адмін...
✅ Знайдено 3 каналів/груп

======================================================================
📢 Парсинг Admin Log: Мій Канал
   ID: -1001234567890
   Username: @my_channel
======================================================================
📊 Отримання подій за останні 48 годин...
➕ НОВИЙ | Іван Петров (@ivan_petrov) | 🔗 https://t.me/+abc123...
🔄 ОНОВЛЕНО | Марія Іванова (@maria) | ❌ Без посилання
➕ НОВИЙ | John Doe (@johndoe) | 🔗 https://t.me/+xyz789...

✅ Парсинг завершено!
   📊 Подій оброблено: 45
   ➕ Нових користувачів: 32
   🔄 Оновлено: 13
```

## ⚠️ Потенційні проблеми та рішення

### Проблема 1: FloodWait (Rate Limiting)
**Опис:** Telegram блокує занадто часті запити (300+ секунд очікування)

**Рішення в коді:**
- Затримка 1 секунда між запитами
- Автоматичний catch FloodWaitError
- Експоненціальна затримка при помилках

```python
except FloodWaitError as e:
    wait_time = e.seconds
    print(f"⏳ FloodWait: чекаємо {wait_time} секунд...")
    await asyncio.sleep(wait_time + 5)
```

### Проблема 2: Пропущені події (Event Overlap)
**Опис:** Якщо подій багато, API повертає їх сторінками (100 записів)

**Рішення в коді:**
- Пагінація через max_id
- Обробка всіх сторінок подій

```python
while True:
    events = await client(GetAdminLogRequest(..., max_id=max_id, limit=100))
    # обробка...
    if len(events.events) < 100:
        break
    max_id = events.events[-1].id
```

### Проблема 3: Приховані профілі (Privacy Settings)
**Опис:** Користувачі можуть приховати username, фото, тощо

**Рішення в коді:**
- Перевірка на існування полів
- Значення за замовчуванням

```python
username = user.username if user and user.username else ""
last_name = user.last_name if user and hasattr(user, 'last_name') else ""
```

### Проблема 4: Заявки на вступ (Join Requests)
**Опис:** Для закритих каналів події з'являються тільки після схвалення заявки

**Примітка:** Admin Log показує тільки схвалені заявки. Для моніторингу незатверджених заявок використовуйте `types.UpdateBotChatInviteRequest`

### Проблема 5: Видалені посилання
**Опис:** Адміни можуть відкликати (revoke) посилання

**Рішення:** 
- Парсер зберігає посилання в момент події
- Дані залишаються в БД навіть після видалення посилання

## 🔧 Налаштування

### config.py
```python
API_ID = '22584852'
API_HASH = '30e30d49693268fa4b12d5826365bb99'
PHONE = '+380994392876'
DATABASE_PATH = 'analytics.db'
```

### Змінити період парсингу за замовчуванням
```python
# В admin_log_parser.py
await admin_parser.run(channel_id=args.channel, hours_back=48)  # Змініть 48 на потрібне
```

## 📚 Методи API, що використовуються

1. **GetAdminLogRequest** - Головний метод для отримання подій
   - Документація: https://docs.telethon.dev/en/stable/modules/functions.html#telethon.functions.channels.GetAdminLogRequest

2. **GetChatInviteImportersRequest** - Альтернативний метод (в parse_real_invite_users.py)
   - Документація: https://docs.telethon.dev/en/stable/modules/functions.html#telethon.functions.messages.GetChatInviteImportersRequest

3. **download_profile_photo** - Завантаження аватарів
   - Документація: https://docs.telethon.dev/en/stable/modules/client.html#telethon.client.downloads.DownloadMethods.download_profile_photo

## 🗄️ Структура БД

### Таблиця users
```sql
CREATE TABLE users (
    user_id INTEGER PRIMARY KEY,
    username TEXT DEFAULT '',
    first_name TEXT DEFAULT '',
    last_name TEXT DEFAULT '',
    phone TEXT DEFAULT '',
    join_date TEXT NOT NULL,
    last_seen TEXT DEFAULT '',
    avatar_path TEXT DEFAULT '',
    is_premium INTEGER DEFAULT 0,
    is_bot INTEGER DEFAULT 0,
    invite_link TEXT DEFAULT '',
    channel_id INTEGER
)
```

### Таблиця channels
```sql
CREATE TABLE channels (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    username TEXT,
    participants_count INTEGER DEFAULT 0,
    is_private INTEGER DEFAULT 1,
    sync_date TEXT NOT NULL
)
```

## 🔄 Порівняння методів

### GetAdminLog (admin_log_parser.py)
**Переваги:**
- ✅ Ретроспективний аналіз (48 годин назад)
- ✅ Працює навіть коли скрипт був вимкнений
- ✅ Показує точний час входу
- ✅ Включає запрошувальне посилання

**Недоліки:**
- ❌ Ліміт 48 годин
- ❌ Потребує admin прав

### GetChatInviteImporters (parse_real_invite_users.py)
**Переваги:**
- ✅ Без обмеження часу
- ✅ Менше ризик FloodWait

**Недоліки:**
- ❌ Треба знати конкретне посилання
- ❌ Не показує точний час входу

## 💡 Поради

1. **Запускайте регулярно**: Рекомендуємо запускати кожні 12-24 години через cron/scheduler
2. **Використовуйте test_admin_log.py**: Перед першим запуском для діагностики
3. **Комбінуйте методи**: Використовуйте обидва парсери для повноти даних
4. **Зберігайте аватари**: Вони зберігаються в `static/avatars/`

## 📞 Підтримка

Якщо виникають помилки:
1. Запустіть `test_admin_log.py` для діагностики
2. Перевірте права адміністратора в каналі
3. Перевірте API_ID, API_HASH, PHONE в config.py
4. Переконайтесь, що БД створена (запустіть database_migration.py)
