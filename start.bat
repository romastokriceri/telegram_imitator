@echo off
chcp 65001 >nul
title Telegram Channel Analytics - Startup

echo.
echo ╔══════════════════════════════════════════════╗
echo ║        Telegram Channel Analytics            ║
echo ║              Starting System...              ║
echo ╚══════════════════════════════════════════════╝
echo.

:: Перехід до директорії проекту
cd /d "%~dp0"

:: Перевірка Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python не знайдено! Встановіть Python 3.8+
    pause
    exit /b 1
)

:: Активація віртуального середовища (якщо є)
if exist "venv\Scripts\activate.bat" (
    echo 🔧 Активація віртуального середовища...
    call venv\Scripts\activate.bat
)

:: Встановлення залежностей
echo 📦 Перевірка залежностей...
pip install -r python_backend\requirements.txt --quiet

:: Запуск системи
echo 🚀 Запуск Telegram Channel Analytics...
echo.
python run.py

:: Пауза при помилці
if errorlevel 1 (
    echo.
    echo ❌ Система зупинилася з помилкою
    pause
)