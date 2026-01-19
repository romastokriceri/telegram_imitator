# config.py - Конфігурація Telegram API
import os

# Telegram API credentials (отримати на my.telegram.org)
API_ID = os.getenv('TELEGRAM_API_ID', '22584852')
API_HASH = os.getenv('TELEGRAM_API_HASH', '30e30d49693268fa4b12d5826365bb99')
PHONE = os.getenv('TELEGRAM_PHONE', '+380994392876')

# Канал для моніторингу
CHANNEL_USERNAME = os.getenv('CHANNEL_USERNAME', '')
CHANNEL_ID = -2797005982
# -1003069516237  # Буде автоматично визначено

# Bot token (опціонально)
BOT_TOKEN = os.getenv('BOT_TOKEN', '')

# Database
DATABASE_PATH = 'analytics.db'

BOT_USER_ID = int(7676349613)
# Flask API
FLASK_HOST = '127.0.0.1'
FLASK_PORT = 8000
FLASK_DEBUG = True

# Static files
AVATARS_PATH = 'static/avatars'


CHANNELS_LIST = [
    "-1001234567890",
    "-1009876543210",
    "-2797005982",
    "@test_analytics_1232"
    
]