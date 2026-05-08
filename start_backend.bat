@echo off
setlocal
cd /d "%~dp0"

set "FLASK_HOST=0.0.0.0"
set "FLASK_PORT=8000"
set "RUN_BACKEND_ONLY=1"
set "ENABLE_NGROK=0"
set "PYTHONIOENCODING=utf-8"
set "PYTHONLEGACYWINDOWSSTDIO=1"

if exist "venv\Scripts\activate.bat" (
    call "venv\Scripts\activate.bat"
)

echo Starting backend-only mode on %FLASK_HOST%:%FLASK_PORT%
echo The launcher will print a LAN URL you can put into flutter_app\.env.
echo.

python run.py --backend-only
