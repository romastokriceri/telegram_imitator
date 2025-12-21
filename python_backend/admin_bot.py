# admin_bot.py - Telegram бот для керування системою
import asyncio
import subprocess
import psutil
import os
import sys
import json
import sqlite3
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# Конфігурація
BOT_TOKEN = "8279251399:AAGVLnHZiaAxrrKL8Jpk-lG9dpwLR41ylbg"
ADMIN_ID = 994392876  # Твій Telegram ID з config.py
DATABASE_PATH = "python_backend/analytics.db"
PROJECT_PATH = "/path/to/project"  # Змінити на свій шлях

# Ініціалізація бота
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Глобальні змінні
last_sync = None
start_time = datetime.now()

def check_port(port):
    """Перевірка чи працює процес на порту"""
    for conn in psutil.net_connections():
        if conn.laddr.port == port and conn.status == 'LISTEN':
            return True
    return False

def get_process_info(name):
    """Отримати інформацію про процес"""
    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
        if name in proc.info['name']:
            return proc.info
    return None

def get_db_stats():
    """Статистика з бази даних"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM users")
        users_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM invite_links WHERE is_active = 1")
        links_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM users WHERE is_premium = 1")
        premium_count = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'users': users_count,
            'links': links_count,
            'premium': premium_count
        }
    except Exception as e:
        return {'error': str(e)}

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    """Стартове повідомлення"""
    if message.from_user.id != ADMIN_ID:
        await message.reply("❌ Доступ заборонено")
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статус", callback_data="status")],
        [InlineKeyboardButton(text="🔄 Синхронізувати", callback_data="sync")],
        [InlineKeyboardButton(text="🔁 Перезапустити API", callback_data="restart_api")],
        [InlineKeyboardButton(text="📈 Статистика", callback_data="stats")],
        [InlineKeyboardButton(text="📝 Логи", callback_data="logs")]
    ])
    
    await message.reply(
        "🤖 *Панель керування InviteTracer*\n\n"
        "Оберіть дію:",
        parse_mode="Markdown",
        reply_markup=keyboard
    )

@dp.message(Command("status"))
async def cmd_status(message: types.Message):
    """Статус всіх сервісів"""
    if message.from_user.id != ADMIN_ID:
        return
    
    flask_status = "✅ Працює" if check_port(8000) else "❌ Не працює"
    
    uptime = datetime.now() - start_time
    hours = int(uptime.total_seconds() // 3600)
    minutes = int((uptime.total_seconds() % 3600) // 60)
    
    status_text = f"""
📊 *Статус системи*

🌐 Flask API: {flask_status}
⏱ Uptime бота: {hours}г {minutes}хв
🔄 Остання синхронізація: {last_sync or 'Ще не було'}

💾 RAM: {psutil.virtual_memory().percent}%
💻 CPU: {psutil.cpu_percent()}%
"""
    
    await message.reply(status_text, parse_mode="Markdown")

@dp.message(Command("sync"))
async def cmd_sync(message: types.Message):
    """Запустити синхронізацію"""
    if message.from_user.id != ADMIN_ID:
        return
    
    await message.reply("🔄 Запускаю синхронізацію...")
    
    try:
        result = subprocess.run(
            [sys.executable, "python_backend/telegram_sync.py"],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        global last_sync
        last_sync = datetime.now().strftime("%H:%M:%S")
        
        if result.returncode == 0:
            await message.reply("✅ Синхронізація завершена успішно")
        else:
            await message.reply(f"⚠️ Синхронізація завершена з попередженнями:\n`{result.stderr[-500:]}`", parse_mode="Markdown")
            
    except subprocess.TimeoutExpired:
        await message.reply("❌ Таймаут синхронізації (>60 сек)")
    except Exception as e:
        await message.reply(f"❌ Помилка: {str(e)}")

@dp.message(Command("restart"))
async def cmd_restart(message: types.Message):
    """Перезапустити Flask API"""
    if message.from_user.id != ADMIN_ID:
        return
    
    await message.reply("🔁 Перезапускаю Flask API...")
    
    try:
        # Зупиняємо старий процес
        os.system("pkill -f flask_api.py")
        await asyncio.sleep(2)
        
        # Запускаємо новий
        subprocess.Popen(
            [sys.executable, "python_backend/flask_api.py"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        
        await asyncio.sleep(3)
        
        if check_port(8000):
            await message.reply("✅ Flask API перезапущено")
        else:
            await message.reply("❌ Flask API не вдалося запустити")
            
    except Exception as e:
        await message.reply(f"❌ Помилка: {str(e)}")

@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    """Статистика бази даних"""
    if message.from_user.id != ADMIN_ID:
        return
    
    stats = get_db_stats()
    
    if 'error' in stats:
        await message.reply(f"❌ Помилка БД: {stats['error']}")
        return
    
    text = f"""
📈 *Статистика каналу*

👥 Всього користувачів: {stats['users']}
🔗 Активних посилань: {stats['links']}
⭐ Premium користувачів: {stats['premium']}
"""
    
    await message.reply(text, parse_mode="Markdown")

@dp.message(Command("logs"))
async def cmd_logs(message: types.Message):
    """Показати останні логи"""
    if message.from_user.id != ADMIN_ID:
        return
    
    try:
        # Читаємо останні рядки логу
        log_file = "/var/log/flask_api.log"  # або інший шлях
        
        if os.path.exists(log_file):
            with open(log_file, 'r') as f:
                lines = f.readlines()
                last_logs = ''.join(lines[-20:])  # Останні 20 рядків
                
            await message.reply(f"📝 Останні логи:\n```\n{last_logs[-3000:]}```", parse_mode="Markdown")
        else:
            await message.reply("📝 Лог-файл не знайдено")
            
    except Exception as e:
        await message.reply(f"❌ Помилка читання логів: {str(e)}")

@dp.callback_query()
async def process_callback(callback: types.CallbackQuery):
    """Обробка кнопок"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    if callback.data == "status":
        await cmd_status(callback.message)
    elif callback.data == "sync":
        await cmd_sync(callback.message)
    elif callback.data == "restart_api":
        await cmd_restart(callback.message)
    elif callback.data == "stats":
        await cmd_stats(callback.message)
    elif callback.data == "logs":
        await cmd_logs(callback.message)
    
    await callback.answer()

@dp.message(Command("parse"))
async def cmd_parse(message: types.Message):
    """Запустити парсинг користувачів"""
    if message.from_user.id != ADMIN_ID:
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Зібрати всіх користувачів", callback_data="parse_users")],
        [InlineKeyboardButton(text="🌐 Парсити веб посилання", callback_data="parse_web")],
        [InlineKeyboardButton(text="🔄 Повний цикл", callback_data="parse_full")]
    ])
    
    await message.reply(
        "🔍 Оберіть тип парсингу:",
        reply_markup=keyboard
    )

@dp.callback_query(lambda c: c.data.startswith('parse_'))
async def process_parse(callback: types.CallbackQuery):
    """Обробка парсингу"""
    if callback.from_user.id != ADMIN_ID:
        return
    
    parse_type = callback.data.split('_')[1]
    
    if parse_type == "users":
        await callback.message.edit_text("📥 Збираю користувачів через бота...")
        result = subprocess.run([sys.executable, "combined_parser.py", "--step1"], capture_output=True, text=True)
        
    elif parse_type == "web":
        await callback.message.edit_text("🌐 Парсинг веб посилань...")
        result = subprocess.run([sys.executable, "combined_parser.py", "--step2"], capture_output=True, text=True)
        
    elif parse_type == "full":
        await callback.message.edit_text("🔄 Запускаю повний цикл...")
        result = subprocess.run([sys.executable, "combined_parser.py", "--full"], capture_output=True, text=True)
    
    if result.returncode == 0:
        # Парсимо результат
        lines = result.stdout.split('\n')
        stats = [l for l in lines if 'Зібрано' in l or 'Зіставлено' in l]
        await callback.message.edit_text(f"✅ Завершено\n\n" + '\n'.join(stats[-5:]))
    else:
        await callback.message.edit_text(f"❌ Помилка: {result.stderr[:500]}")
    
    await callback.answer()

@dp.message(Command("backup"))
async def cmd_backup(message: types.Message):
    """Створити бекап БД"""
    if message.from_user.id != ADMIN_ID:
        return
    
    try:
        backup_name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        os.system(f"cp {DATABASE_PATH} {backup_name}")
        
        # Відправляємо файл
        with open(backup_name, 'rb') as f:
            await message.reply_document(
                document=types.BufferedInputFile(
                    f.read(),
                    filename=backup_name
                ),
                caption=f"💾 Бекап бази даних\nРозмір: {os.path.getsize(backup_name) // 1024} KB"
            )
        
        os.remove(backup_name)
        
    except Exception as e:
        await message.reply(f"❌ Помилка бекапу: {str(e)}")

# Автоматичні повідомлення про помилки
async def send_error_notification(error_text):
    """Відправка повідомлення про помилку адміну"""
    try:
        await bot.send_message(
            ADMIN_ID,
            f"🚨 *Помилка в системі*\n\n`{error_text}`",
            parse_mode="Markdown"
        )
    except:
        pass

async def monitoring_task():
    """Фонова задача моніторингу"""
    while True:
        try:
            # Перевіряємо Flask API кожні 5 хвилин
            if not check_port(8000):
                await send_error_notification("Flask API не відповідає!")
                
                # Спроба автоматичного перезапуску
                subprocess.Popen(
                    [sys.executable, "python_backend/flask_api.py"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                
            await asyncio.sleep(300)  # 5 хвилин
            
        except Exception as e:
            print(f"Monitoring error: {e}")
            await asyncio.sleep(60)

async def main():
    """Запуск бота"""
    print(f"Starting admin bot...")
    print(f"Admin ID: {ADMIN_ID}")
    
    # Запускаємо моніторинг
    asyncio.create_task(monitoring_task())
    
    # Видаляємо старі вебхуки якщо є
    await bot.delete_webhook(drop_pending_updates=True)
    
    # Запускаємо polling
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())