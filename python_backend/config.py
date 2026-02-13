# config.py - РљРѕРЅС„С–РіСѓСЂР°С†С–СЏ Telegram API
import os

# Telegram API credentials (РѕС‚СЂРёРјР°С‚Рё РЅР° my.telegram.org)
API_ID = int(os.getenv('TELEGRAM_API_ID', '22584852'))
API_HASH = os.getenv('TELEGRAM_API_HASH', '30e30d49693268fa4b12d5826365bb99')
PHONE = os.getenv('TELEGRAM_PHONE', '+380994392876')

# РљР°РЅР°Р» РґР»СЏ РјРѕРЅС–С‚РѕСЂРёРЅРіСѓ
CHANNEL_USERNAME = os.getenv('CHANNEL_USERNAME', '')
CHANNEL_ID = -2797005982
# -1003069516237  # Р‘СѓРґРµ Р°РІС‚РѕРјР°С‚РёС‡РЅРѕ РІРёР·РЅР°С‡РµРЅРѕ

# Bot token (РѕРїС†С–РѕРЅР°Р»СЊРЅРѕ)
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
