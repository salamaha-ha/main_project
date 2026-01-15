# ⚡ Быстрый старт за 5 минут

## 1️⃣ Получите токены

### Telegram Bot Token
1. Откройте [@BotFather](https://t.me/BotFather)
2. `/newbot` → следуйте инструкциям
3. Скопируйте токен: `1234567890:ABCdef...`

### OpenAI API Key
- [platform.openai.com](https://platform.openai.com) → API Keys
- Или [proxyapi.ru](https://proxyapi.ru) (русский прокси)

### Admin Chat ID
- [@userinfobot](https://t.me/userinfobot) → скопируйте ваш ID

## 2️⃣ Установите

```bash
cd nutrition_bot
python3.11 -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

## 3️⃣ Настройте

```bash
cp .env.example .env
nano .env  # или любой редактор
```

Заполните в `.env`:
```env
BOT_TOKEN=ваш_токен
OPENAI_API_KEY=ваш_ключ
ADMIN_CHAT_ID=ваш_id
```

## 4️⃣ Запустите

```bash
# Linux/macOS
./run.sh

# Windows
run.bat

# Вручную
python bot.py
```

## 5️⃣ Тестируйте

1. Найдите бота в Telegram
2. `/start`
3. Попробуйте:
   - 🔢 КБЖУ
   - 🧠 DEBQ тест
   - 📋 План питания
   - ❓ FAQ

---

**Проблемы?** Смотрите [INSTALL.md](INSTALL.md)

**Документация:** [README.md](README.md)

