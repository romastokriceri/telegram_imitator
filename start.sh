#!/bin/bash

# Telegram Channel Analytics - Startup Script
clear

echo "╔══════════════════════════════════════════════╗"
echo "║        Telegram Channel Analytics            ║"
echo "║              Starting System...              ║"
echo "╚══════════════════════════════════════════════╝"
echo

# Перехід до директорії скрипта
cd "$(dirname "$0")"

# Перевірка Python
if ! command -v python3 &> /dev/null; then
    if ! command -v python &> /dev/null; then
        echo "❌ Python не знайдено! Встановіть Python 3.8+"
        read -p "Натисніть Enter для виходу..."
        exit 1
    fi
    PYTHON_CMD="python"
else
    PYTHON_CMD="python3"
fi

echo "✅ Python знайдено: $($PYTHON_CMD --version)"

# Активація віртуального середовища (якщо є)
if [ -f "venv/bin/activate" ]; then
    echo "🔧 Активація віртуального середовища..."
    source venv/bin/activate
fi

# Встановлення залежностей
echo "📦 Перевірка залежностей..."
$PYTHON_CMD -m pip install -r python_backend/requirements.txt --quiet

# Запуск системи
echo "🚀 Запуск Telegram Channel Analytics..."
echo
$PYTHON_CMD run.py

# Пауза при помилці
if [ $? -ne 0 ]; then
    echo
    echo "❌ Система зупинилася з помилкою"
    read -p "Натисніть Enter для виходу..."
fi