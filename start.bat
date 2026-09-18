@echo off
chcp 65001 >nul
title Telegram Channel Analytics - Startup

cd /d "%~dp0"

echo.
echo Starting Telegram Channel Analytics...
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo Python 3.8+ is required.
    pause
    exit /b 1
)

if exist "venv\Scripts\activate.bat" (
    call "venv\Scripts\activate.bat"
)

set "ENABLE_NGROK=1"
set "PYTHONIOENCODING=utf-8"
set "PYTHONLEGACYWINDOWSSTDIO=1"

echo Checking backend dependencies...
pip install -r python_backend\requirements.txt --quiet

echo Launching system...
echo.
python run.py

if errorlevel 1 (
    echo.
    echo System stopped with an error.
    pause
)
