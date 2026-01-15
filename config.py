"""Конфигурация бота."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Базовые пути
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / os.getenv("DATA_DIR", "data")

# Telegram
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID")  # Чат для уведомлений о пользователях
DEV_ADMIN_ID = os.getenv("DEV_ADMIN_ID", "355011396")  # ID разработчика с админскими правами
PAYMENT_TOKEN = os.getenv("PAYMENT_TOKEN")  # ЮКасса провайдер токен

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.proxyapi.ru/openai/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")

# Подписка
TRIAL_DAYS = int(os.getenv("TRIAL_DAYS", "5"))
SUBSCRIPTION_PRICE = 50000  # 500 рублей в копейках

# Файлы данных
PLAN_MD_PATH = DATA_DIR / "plan.md"
FAQ_MD_PATH = DATA_DIR / "faq.md"
DB_PATH = DATA_DIR / "users.json"
INDEX_PATH = DATA_DIR / "faiss.index"
META_PATH = DATA_DIR / "meta.pkl"

# Создаём директорию для данных, если её нет
DATA_DIR.mkdir(exist_ok=True)

