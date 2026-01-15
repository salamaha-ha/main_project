@echo off
chcp 65001 >nul

echo 🥗 Запуск Нейро-ассистента по питанию...

REM Проверка наличия .env
if not exist .env (
    echo ⚠️  Файл .env не найден!
    echo 📝 Скопируйте .env.example в .env и заполните необходимые переменные
    pause
    exit /b 1
)

REM Проверка виртуального окружения
if not exist venv (
    echo 📦 Создаю виртуальное окружение...
    python -m venv venv
)

REM Активация виртуального окружения
echo 🔧 Активирую виртуальное окружение...
call venv\Scripts\activate.bat

REM Установка зависимостей
echo 📥 Проверяю зависимости...
pip install -q -r requirements.txt

REM Проверка наличия базы знаний
if not exist data\plan.md (
    echo ⚠️  Файл plan.md не найден в папке data\
    pause
    exit /b 1
)

if not exist data\faq.md (
    echo ⚠️  Файл faq.md не найден в папке data\
    pause
    exit /b 1
)

REM Запуск бота
echo 🚀 Запускаю бота...
python bot.py

pause

