#!/bin/bash

# Скрипт для запуска RentBook бота
# Автор: RentBook Team

echo "🤖 Запуск RentBook бота..."

# Переходим в директорию бота
cd "$(dirname "$0")"

# Проверяем наличие виртуального окружения
if [ ! -d "venv" ]; then
    echo "❌ Виртуальное окружение не найдено!"
    echo "   Создайте виртуальное окружение командой: python -m venv venv"
    exit 1
fi

# Активируем виртуальное окружение
echo "🔧 Активация виртуального окружения..."
source venv/bin/activate

# Проверяем наличие зависимостей
if [ ! -f "requirements.txt" ]; then
    echo "❌ Файл requirements.txt не найден!"
    exit 1
fi

# Устанавливаем зависимости (если нужно)
echo "📦 Проверка зависимостей..."
pip install -r requirements.txt --quiet

# Запускаем бота
echo "🚀 Запуск бота..."
python bot.py

# Деактивируем виртуальное окружение
deactivate

echo "👋 Бот остановлен."
