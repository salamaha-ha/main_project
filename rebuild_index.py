"""Скрипт для пересоздания FAISS индекса."""
import sys
from pathlib import Path

# Добавляем текущую директорию в путь
sys.path.insert(0, str(Path(__file__).parent))

from services.rag import rag

print("🔄 Пересоздание FAISS индекса...")

# Инициализируем клиент перед пересозданием индекса
rag._ensure_initialized()

# Пересоздаем индекс
rag._build_index()

print("✅ Индекс успешно пересоздан!")
print(f"📊 Количество документов в индексе: {rag.index.ntotal if rag.index else 0}")

