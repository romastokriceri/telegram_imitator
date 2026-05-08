# Telegram Channel Analytics

A system for monitoring Telegram channels, syncing invite links, and providing analytics via a Flask API + Flutter app.

## Overview

This project includes:
- Python backend for Telegram data collection and sync
- Flask REST API for analytics endpoints
- Flutter desktop/mobile client
- SQLite storage for users, channels, and invite links

## Main Backend Components

Core backend files:
- `python_backend/config.py` - Telegram/API configuration
- `python_backend/database_migration.py` - DB schema and migrations
- `python_backend/telegram_userbot.py` - real-time Telegram monitoring
- `python_backend/telegram_sync.py` - sync channels/invite links
- `python_backend/flask_api.py` - REST API
- `python_backend/admin_log_parser.py` - unified admin logs/importers utility
- `run.py` - main launcher for backend + UI orchestration

## Quick Start

### 1. Install backend dependencies
```bash
cd python_backend
pip install -r requirements.txt
```

### 2. Configure Telegram credentials
Update `python_backend/config.py`:
- `API_ID` and `API_HASH` from https://my.telegram.org
- `PHONE` with your Telegram account number
- Optional: `CHANNEL_ID` / `CHANNEL_USERNAME`

### 3. Prepare database
```bash
cd python_backend
python database_migration.py
```

### 4. Run the system
From repository root:
```bash
python run.py
```

Alternative (backend only):
```bash
start_backend.bat
```

### 5. Run Flutter app (optional)
```bash
cd flutter_app
flutter pub get
flutter run
```

## PC Backend + Mac/Android Frontend

Use this flow when the backend stays on your Windows PC and the frontend runs on a Mac simulator or an Android phone.

1. Start the backend on the PC:
```bat
start_backend.bat
```
This runs the backend in backend-only mode, binds Flask to `0.0.0.0`, and prints a LAN API URL such as `http://192.168.x.x:8000/api/status`.

2. Create a local frontend env file on the machine that runs Flutter:
```bash
cd flutter_app
cp .env.example .env
```
Then replace the sample IP in `flutter_app/.env` with the LAN IP printed by the backend launcher.

3. Run the frontend on the Mac simulator, macOS app, or another Flutter device:
```bash
cd flutter_app
flutter devices
dart run tool/run_frontend.dart --device <device-id>
```

4. Run the frontend on an Android phone:
```bash
cd flutter_app
flutter devices
dart run tool/run_frontend.dart --device <android-device-id>
```

Notes:
- If you run Android Emulator on the same machine as the backend, the app now falls back to `10.0.2.2` automatically, so no extra API flag is required.
- For physical phones and remote Macs, keep using `flutter_app/.env` or pass `--api-base-url` / `--api-host` to `tool/run_frontend.dart`.

## macOS Quick Start (Flutter UI)

Use this when setting up on a new Mac to avoid Xcode/CLI tools issues.

1. Install Xcode (App Store), then open it once to finish setup.
2. Install Command Line Tools and accept the license:
```bash
xcode-select --install
sudo xcodebuild -license accept
```
3. Ensure the correct Xcode path is selected (if you have multiple):
```bash
sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer
xcode-select -p
```
4. Verify Flutter can see Xcode:
```bash
flutter doctor
```
5. Run the macOS app:
```bash
cd flutter_app
flutter pub get
flutter run -d macos
```

Optional UI flags (useful on macOS):
- Keep simulated iOS chrome (status bar/home indicator) on macOS:
```bash
flutter run -d macos --dart-define=FORCE_SIMULATED_IOS_CHROME=true
```
- Disable simulated iOS chrome everywhere:
```bash
flutter run -d macos --dart-define=SIMULATE_IOS_CHROME=false
```

## Backend Features

- Real-time new member tracking
- Invite-link synchronization and usage analytics
- Admin/channel data sync
- Avatars storage
- REST API for frontend
- JSON export endpoints

## API (high-level)

Common endpoints:
- `GET /api/status`
- `GET /api/users`
- `GET /api/admins`
- `GET /api/channels`
- `GET /api/invite-links`
- `GET /api/analytics`
- `POST /api/sync-telegram`

## Admin Event Logs Utility

Unified utility file:
- `python_backend/admin_log_parser.py`

Subcommands:
1. `channels` - list channels/groups where account has admin/creator rights
2. `event-logs` - parse Admin Log via MTProto (`GetAdminLogRequest`)
3. `importers` - parse users by invite links (`GetChatInviteImportersRequest`)
4. `full` - run `event-logs` and `importers` sequentially

Usage:
```bash
cd python_backend

# List admin channels
python admin_log_parser.py channels

# Parse Admin Log for last 48 hours
python admin_log_parser.py event-logs --hours 48

# Parse invite importers
python admin_log_parser.py importers

# Recommended full mode
python admin_log_parser.py full --hours 48

# Single channel example
python admin_log_parser.py full --channel -1001234567890 --hours 72
```

## Notes

- Use channel IDs in `-100...` format for channels/supergroups.
- Your account must have admin rights for Admin Log and invite-related operations.
- Session files, logs, browser profiles, and generated avatars are runtime artifacts and should not be treated as core source files.

## Доступні команди

| Команда        | Що робить                                              |
|----------------|--------------------------------------------------------|
| `make setup`   | Повне налаштування на новому Mac                       |
| `make run`     | Автоматично знаходить симулятор і запускає             |
| `make fix`     | Всі фікси сумісності Flutter 3.10                      |
| `make check`   | Діагностика типових проблем                            |
| `make pull-run`| `git pull` + `fix` + `run`                             |
| `make sim-list`| Список симуляторів                                     |

`make run` сам знаходить активний симулятор — якщо є **Booted**, бере його, інакше шукає **iPhone 14 Pro Max**.  
API URL підхоплює з `.env` або падає на дефолтний `192.168.2.108`.
