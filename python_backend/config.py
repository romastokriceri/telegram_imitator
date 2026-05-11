# config.py - РљРѕРЅС„С–РіСѓСЂР°С†С–СЏ Telegram API
import os


def _env_bool(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def _env_int(name, default=None):
    value = os.getenv(name)
    if value is None or value.strip() == '':
        return default
    return int(value)

# Telegram API credentials (РѕС‚СЂРёРјР°С‚Рё РЅР° my.telegram.org)
API_ID = int(os.getenv('TELEGRAM_API_ID', '22584852'))
API_HASH = os.getenv('TELEGRAM_API_HASH', '30e30d49693268fa4b12d5826365bb99')
PHONE = os.getenv('TELEGRAM_PHONE', '+380994392876')

# РљР°РЅР°Р» РґР»СЏ РјРѕРЅС–С‚РѕСЂРёРЅРіСѓ
CHANNEL_USERNAME = os.getenv('CHANNEL_USERNAME', '')
CHANNEL_ID = _env_int('CHANNEL_ID', -1002797005982)
# -1003069516237  # Р‘СѓРґРµ Р°РІС‚РѕРјР°С‚РёС‡РЅРѕ РІРёР·РЅР°С‡РµРЅРѕ

# Bot token (РѕРїС†С–РѕРЅР°Р»СЊРЅРѕ)
BOT_TOKEN = os.getenv('BOT_TOKEN', '')

# Project paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Database
DATABASE_PATH = os.path.join(BASE_DIR, 'analytics.db')

BOT_USER_ID = int(7676349613)
# Flask API
FLASK_HOST = os.getenv('FLASK_HOST', '127.0.0.1')
FLASK_PORT = int(os.getenv('FLASK_PORT', '8000'))
FLASK_DEBUG = _env_bool('FLASK_DEBUG', False)
FLASK_USE_RELOADER = _env_bool('FLASK_USE_RELOADER', False)

# Static files
AVATARS_PATH = os.path.join(BASE_DIR, 'static', 'avatars')


CHANNELS_LIST = [
    "-1001234567890",
    "-1009876543210",
    "-1002797005982",
    "@test_analytics_1232"
    
]
