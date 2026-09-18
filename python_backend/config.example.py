# Copy this file to config.py and fill in values from my.telegram.org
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


API_ID = int(os.getenv('TELEGRAM_API_ID', '0'))
API_HASH = os.getenv('TELEGRAM_API_HASH', '')
PHONE = os.getenv('TELEGRAM_PHONE', '')

CHANNEL_USERNAME = os.getenv('CHANNEL_USERNAME', '')
CHANNEL_ID = _env_int('CHANNEL_ID')

BOT_TOKEN = os.getenv('BOT_TOKEN', '')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, 'analytics.db')

BOT_USER_ID = int(os.getenv('BOT_USER_ID', '0'))

FLASK_HOST = os.getenv('FLASK_HOST', '127.0.0.1')
FLASK_PORT = int(os.getenv('FLASK_PORT', '8000'))
FLASK_DEBUG = _env_bool('FLASK_DEBUG', False)
FLASK_USE_RELOADER = _env_bool('FLASK_USE_RELOADER', False)

AVATARS_PATH = os.path.join(BASE_DIR, 'static', 'avatars')

CHANNELS_LIST = []
