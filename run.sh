#!/bin/bash

# Скрипт быстрого запуска бота

echo "🥗 Запуск Нейро-ассистента по питанию..."

# Проверка наличия .env
if [ ! -f .env ]; then
    echo "⚠️  Файл .env не найден!"
    echo "📝 Скопируйте .env.example в .env и заполните необходимые переменные:"
    echo "   cp .env.example .env"
    exit 1
fi

# Проверка виртуального окружения
if [ ! -d "venv" ]; then
    echo "📦 Создаю виртуальное окружение..."
    python3.11 -m venv venv
fi

# Активация виртуального окружения
echo "🔧 Активирую виртуальное окружение..."
source venv/bin/activate

# Установка зависимостей
echo "📥 Проверяю зависимости..."
pip install -q -r requirements.txt

# Проверка наличия базы знаний
if [ ! -f "data/plan.md" ] || [ ! -f "data/faq.md" ]; then
    echo "⚠️  Файлы plan.md или faq.md не найдены в папке data/"
    echo "📝 Создайте эти файлы перед запуском бота"
    exit 1
fi

# Запуск бота
echo "🚀 Запускаю бота..."
python bot.py

