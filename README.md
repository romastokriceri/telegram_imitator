# Telegram Channel Analytics

Система для моніторингу та аналітики Telegram каналів з відслідковуванням запрошувальних посилань.

## 🚀 Швидкий старт

### 1. Налаштування Python Backend
```bash
cd python_backend
pip install -r requirements.txt
```

### 2. Конфігурація
Відредагуйте `python_backend/config.py`:
- `API_ID` та `API_HASH` - отримати на https://my.telegram.org
- `PHONE` - ваш номер телефону
- `CHANNEL_USERNAME` - ваш канал (@example_channel)

### 3. Запуск
```bash
cd python_backend
python run.py
```

### 4. Flutter додаток
```bash
cd flutter_app
flutter pub get
flutter run
```

## 📱 Функції
- ✅ Real-time моніторинг нових підписників
- ✅ Відслідковування запрошувальних посилань
- ✅ Завантаження аватарок
- ✅ REST API для Flutter
- ✅ SQLite база даних
- ✅ Експорт аналітики

## 🔧 Структура проєкту
```
├── python_backend/          # Python userbot + API
│   ├── config.py           # Конфігурація
│   ├── telegram_userbot.py # Real-time моніторинг
│   ├── flask_api.py        # REST API
│   ├── database_init.py    # База даних
│   └── run.py             # Запуск системи
└── flutter_app/           # Flutter UI
    ├── lib/models/        # Моделі даних
    ├── lib/services/      # HTTP сервіси
    ├── lib/screens/       # Екрани
    └── lib/widgets/       # Віджети
```
