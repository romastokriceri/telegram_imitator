# 🧪 Тестування Telegram модулів

Автоматичні тести для перевірки функціональності парсингу Telegram каналів.

## 📋 Зміст

- [Швидкий старт](#швидкий-старт)
- [Структура тестів](#структура-тестів)
- [Використання](#використання)
- [Що тестується](#що-тестується)
- [Вирішення проблем](#вирішення-проблем)

## 🚀 Швидкий старт

### Запуск всіх тестів

```bash
python run_all_tests.py
```

### Запуск з детальним виводом

```bash
python run_all_tests.py -v
```

### Запуск конкретного модуля

```bash
python run_all_tests.py -m test_admin_log_parser
```

## 📁 Структура тестів

```
project/
├── run_all_tests.py                 # Єдиний файл для запуску всіх тестів
├── test_admin_log_parser.py         # Тести для admin_log_parser.py
├── tests/
│   └── scripts/
│       ├── test_admin_log.py        # Базові тести з'єднання
│       └── test_parser.py           # Додаткові тести парсера
└── python_backend/
    └── admin_log_parser.py          # Основний модуль що тестується
```

## 🎯 Використання

### Основні команди

```bash
# Запустити всі тести
python run_all_tests.py

# Детальний вивід кожного тесту
python run_all_tests.py --verbose

# Зупинка на першій помилці
python run_all_tests.py --failfast

# Запустити конкретний модуль
python run_all_tests.py --module test_admin_log_parser

# Вимкнути кольоровий вивід
python run_all_tests.py --no-color

# Комбінування опцій
python run_all_tests.py -v -f
```

### Параметри командного рядка

| Параметр | Короткий | Опис |
|----------|----------|------|
| `--verbose` | `-v` | Детальний вивід тестів |
| `--failfast` | `-f` | Зупинка на першій помилці |
| `--module` | `-m` | Запустити конкретний модуль |
| `--pattern` | `-p` | Шаблон пошуку файлів (default: test_*.py) |
| `--no-color` | | Вимкнути кольоровий вивід |

## 🔬 Що тестується

### test_admin_log_parser.py

#### 1. LRU Cache
- ✅ Обмеження розміру кешу
- ✅ Правильний порядок видалення елементів (LRU)
- ✅ Оновлення позиції при доступі

#### 2. Функції перетворення дат
- ✅ Конвертація naive datetime в UTC
- ✅ Збереження timezone для aware datetime

#### 3. Основний клас AdminLogParser
- ✅ Створення директорії для аватарів
- ✅ Ініціалізація кешу користувачів
- ✅ Витягування last_seen для різних статусів:
  - Online (з expires)
  - Offline (з was_online)
  - Recently/LastWeek/LastMonth
- ✅ Визначення типів подій (join/invite/leave/other)
- ✅ Витягування invite links
- ✅ Витягування target user_id
- ✅ Завантаження аватарів
- ✅ Завантаження користувачів з кешу/map

#### 4. Операції з базою даних
- ✅ INSERT OR REPLACE
- ✅ UPDATE BY ID
- ✅ Витягування колонок таблиці

### test_admin_log.py

- ✅ Перевірка авторизації Telegram клієнта
- ✅ Перевірка структури об'єктів
- ✅ Обробка FloodWaitError

## 📊 Приклад виводу

```
================================================================================
 🚀 ЗАПУСК АВТОМАТИЧНИХ ТЕСТІВ TELEGRAM-МОДУЛІВ
================================================================================
 📅 Час запуску: 2024-02-13 15:30:45
 🐍 Python версія: 3.11.5
================================================================================

🔍 Пошук тестів...
✓ Знайдено 25 тестів

🏃 Запуск тестів...

test_cache_limit (test_admin_log_parser.TestLRUCache) ▶  ✓ (0.01s)
test_cache_lru_order (test_admin_log_parser.TestLRUCache) ▶  ✓ (0.01s)
test_naive_datetime (test_admin_log_parser.TestIsoUtc) ▶  ✓ (0.00s)
...

================================================================================
 📊 ПІДСУМОК ТЕСТУВАННЯ
================================================================================
 ⏱️  Час виконання: 5.23s
 📝 Всього тестів: 25
 ✅ Успішно: 25
================================================================================
 🎉 ВСІ ТЕСТИ ПРОЙДЕНО УСПІШНО!
================================================================================
```

## 🛠️ Вирішення проблем

### Помилка: "Module not found"

```bash
# Встановіть необхідні залежності
pip install telethon unittest2

# Або з requirements.txt
pip install -r requirements.txt
```

### Помилка: "No tests found"

Перевірте структуру папок:
```bash
# Має бути така структура:
tests/
  scripts/
    test_*.py
```

### Помилка авторизації Telegram

```bash
# Перевірте config.py
# Має містити: API_ID, API_HASH, PHONE
```

### Async тести не працюють

Runner автоматично патчить unittest для підтримки async тестів.
Якщо виникають проблеми, перевірте версію Python (потрібна 3.7+).

## 📝 Додавання власних тестів

### Створення нового тестового файлу

```python
# tests/scripts/test_my_module.py
import unittest
import asyncio

class TestMyModule(unittest.TestCase):
    
    def test_something(self):
        """Опис тесту"""
        result = my_function()
        self.assertEqual(result, expected_value)
    
    async def test_async_something(self):
        """Async тест"""
        result = await my_async_function()
        self.assertTrue(result)

if __name__ == '__main__':
    unittest.main()
```

### Запуск нового тесту

```bash
# Автоматично знайдеться через run_all_tests.py
python run_all_tests.py

# Або окремо
python run_all_tests.py -m test_my_module
```

## 🎨 Кольорове маркування

- 🟢 `.` - Тест пройдено успішно
- 🔴 `F` - Тест провалено (assertion failed)
- 🔴 `E` - Помилка виконання (exception)
- 🟡 `s` - Тест пропущено (skipped)

## 📚 Корисні посилання

- [Python unittest документація](https://docs.python.org/3/library/unittest.html)
- [Telethon документація](https://docs.telethon.dev/)
- [Async unittest приклади](https://docs.python.org/3/library/unittest.html#unittest.IsolatedAsyncioTestCase)

## 🤝 Contribution

При додаванні нових тестів дотримуйтесь:

1. Назви файлів: `test_*.py`
2. Назви класів: `Test*`
3. Назви методів: `test_*`
4. Додавайте docstrings до кожного тесту
5. Групуйте пов'язані тести в окремі класи

## 📄 Ліцензія

MIT


 Корисні команди для збірки
powershell# Перевірка розміру збірки
flutter build windows --release --analyze-size

# Збірка з debug інформацією (для тестування)
flutter build windows --debug

# Збірка з profile режимом (для профілювання продуктивності)
flutter build windows --profile

# Очистка та повна пересбірка
flutter clean
flutter pub get
flutter build windows --release

🎨 Важливо для вашого проєкту:
Переконайтесь що файл assets/bg.jpg правильно вказаний у pubspec.yaml:
yamlflutter:
  assets:
    - assets/
Якщо ні, додайте цей розділ і запустіть:
powershellflutter pub get
flutter build windows --release

📊 Після встановлення напишіть:
powershellflutter doctor -v
