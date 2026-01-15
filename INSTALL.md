# 📋 Инструкция по установке

## Быстрый старт (5 минут)

### 1. Получите токены

#### Telegram Bot Token
1. Откройте [@BotFather](https://t.me/BotFather) в Telegram
2. Отправьте `/newbot`
3. Следуйте инструкциям (имя бота, username)
4. Скопируйте полученный токен

#### OpenAI API Key
1. Зарегистрируйтесь на [platform.openai.com](https://platform.openai.com)
2. Или используйте ProxyAPI: [proxyapi.ru](https://proxyapi.ru)
3. Создайте API ключ
4. Скопируйте ключ

#### Admin Chat ID
1. Напишите [@userinfobot](https://t.me/userinfobot) в Telegram
2. Скопируйте ваш Chat ID (число)

### 2. Установите зависимости

```bash
# Клонируйте или распакуйте проект
cd nutrition_bot

# Создайте виртуальное окружение
python3.11 -m venv venv

# Активируйте (Linux/macOS)
source venv/bin/activate

# Активируйте (Windows)
venv\Scripts\activate

# Установите зависимости
pip install -r requirements.txt
```

### 3. Настройте конфигурацию

```bash
# Скопируйте пример конфигурации
cp .env.example .env

# Отредактируйте .env (nano, vim или любой редактор)
nano .env
```

Заполните в `.env`:

```env
BOT_TOKEN=ваш_токен_от_BotFather
OPENAI_API_KEY=ваш_ключ_openai
ADMIN_CHAT_ID=ваш_telegram_chat_id
```

### 4. Запустите бота

#### Linux/macOS
```bash
chmod +x run.sh
./run.sh
```

#### Windows
```cmd
run.bat
```

#### Или вручную
```bash
python bot.py
```

## Детальная установка

### Требования

- Python 3.11+ ([скачать](https://www.python.org/downloads/))
- pip (устанавливается вместе с Python)
- 500 МБ свободного места
- Интернет-соединение

### Установка Python

#### macOS
```bash
brew install python@3.11
```

#### Ubuntu/Debian
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3-pip
```

#### Windows
Скачайте с [python.org](https://www.python.org/downloads/) и установите.

### Проверка установки

```bash
python3.11 --version  # Должно быть >= 3.11
pip --version         # Должно быть >= 21.0
```

### Структура .env файла

```env
# === Обязательные параметры ===

# Токен Telegram бота (от @BotFather)
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz

# OpenAI API ключ
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxx

# ID админ-чата для логов
ADMIN_CHAT_ID=123456789

# === Опциональные параметры ===

# Базовый URL для OpenAI API (если используете proxy)
OPENAI_BASE_URL=https://api.proxyapi.ru/openai/v1

# Модель OpenAI (по умолчанию gpt-4o-mini)
OPENAI_MODEL=gpt-4o-mini

# Модель для эмбеддингов (по умолчанию text-embedding-3-small)
EMBED_MODEL=text-embedding-3-small

# Длительность триала в днях (по умолчанию 3)
TRIAL_DAYS=3

# Папка с данными (по умолчанию data)
DATA_DIR=data
```

### Подготовка базы знаний

Файлы должны быть в папке `data/`:

#### data/plan.md
Планы питания с граммовками по диапазонам калорий.

Структура:
```markdown
## День 1

### Завтрак (1200-1400 ккал)
- Овсянка: 40 г
- Яблоко: 1 шт

### Завтрак (1500-1700 ккал)
- Овсянка: 50 г
- Яблоко: 1 шт
- Орехи: 10 г

...
```

#### data/faq.md
База знаний для FAQ.

Структура:
```markdown
# FAQ

## Вопрос 1

Ответ...

## Вопрос 2

Ответ...
```

Примеры файлов уже включены в проект.

### Первый запуск

При первом запуске бот:
1. Создаст папку `data/` (если её нет)
2. Прочитает `plan.md` и `faq.md`
3. Построит FAISS индекс (занимает ~30 сек)
4. Создаст файл БД `users.json`
5. Запустится в режиме polling

В логах вы увидите:
```
INFO - ✅ FAISS индекс построен: 64 документов
INFO - 🚀 Бот запускается...
INFO - Start polling
```

## Тестирование

1. Найдите бота в Telegram по username (который задали в BotFather)
2. Отправьте `/start`
3. Попробуйте:
   - Рассчитать КБЖУ
   - Пройти DEBQ тест
   - Получить план питания
   - Задать вопрос в FAQ

## Возможные проблемы

### ModuleNotFoundError: No module named 'aiogram'

**Решение:**
```bash
# Убедитесь, что активировано виртуальное окружение
source venv/bin/activate  # или venv\Scripts\activate (Windows)

# Переустановите зависимости
pip install -r requirements.txt
```

### ERROR - BOT_TOKEN не задан в .env файле!

**Решение:**
```bash
# Проверьте наличие файла .env
ls -la .env

# Если нет, создайте из примера
cp .env.example .env

# Отредактируйте и добавьте токен
nano .env
```

### FileNotFoundError: plan.md или faq.md не найдены

**Решение:**
```bash
# Убедитесь, что файлы есть в папке data/
ls data/

# Если нет, создайте их
touch data/plan.md data/faq.md

# Или используйте примеры из проекта (они уже есть)
```

### SSL ошибки при работе с OpenAI API

**Решение:**
```bash
# macOS
pip install certifi
/Applications/Python\ 3.11/Install\ Certificates.command

# Linux
sudo apt install ca-certificates
pip install --upgrade certifi
```

### Бот не отвечает

**Проверьте:**
1. Токен правильный? (скопируйте заново из BotFather)
2. Интернет работает?
3. В логах нет ошибок?
4. Бот запущен? (должна быть надпись "Start polling")

## Обновление проекта

```bash
# Активируйте окружение
source venv/bin/activate

# Обновите зависимости
pip install --upgrade -r requirements.txt

# Перезапустите бота
python bot.py
```

## Деплой на сервер

### VPS/Dedicated сервер

```bash
# Установите supervisor (Linux)
sudo apt install supervisor

# Создайте конфиг /etc/supervisor/conf.d/nutrition_bot.conf
[program:nutrition_bot]
directory=/home/user/nutrition_bot
command=/home/user/nutrition_bot/venv/bin/python bot.py
autostart=true
autorestart=true
stderr_logfile=/var/log/nutrition_bot.err.log
stdout_logfile=/var/log/nutrition_bot.out.log

# Запустите
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start nutrition_bot
```

### Docker

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "bot.py"]
```

```bash
docker build -t nutrition_bot .
docker run -d --env-file .env nutrition_bot
```

## Переход на webhook (для продакшена)

Webhook быстрее и надёжнее polling.

```python
# Замените в bot.py:
# await dp.start_polling(bot)

# На:
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

async def on_startup(bot: Bot):
    await bot.set_webhook(f"{WEBHOOK_URL}/webhook")

app = web.Application()
webhook_requests_handler = SimpleRequestHandler(dp, bot)
webhook_requests_handler.register(app, path="/webhook")
setup_application(app, dp, bot=bot)

web.run_app(app, host="0.0.0.0", port=8080)
```

## Поддержка

При проблемах:
1. Проверьте логи бота
2. Сверьте конфигурацию с примером
3. Убедитесь, что все файлы на месте
4. Попробуйте переустановить зависимости

---

💡 **Совет:** Для разработки используйте polling, для продакшена — webhook + supervisor/systemd.

