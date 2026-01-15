"""RAG система на FAISS для ответов из базы знаний."""
import re
import time
import pickle
from typing import List
import numpy as np
import faiss
from openai import OpenAI

from config import (
    OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL, EMBED_MODEL,
    PLAN_MD_PATH, FAQ_MD_PATH, INDEX_PATH, META_PATH
)
from .prompts import SYSTEM_PROMPT

# Импортируем монитор производительности
try:
    from utils.performance import monitor
except ImportError:
    monitor = None


class RAGSystem:
    """RAG система для поиска по базе знаний."""
    
    def __init__(self):
        self.client = None
        self.index = None
        self.docs = None
        self._initialized = False
    
    def _ensure_initialized(self):
        """Ленивая инициализация при первом использовании."""
        if self._initialized:
            return
        
        if not OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY не задан! "
                "Создайте .env файл из .env.example и заполните необходимые переменные."
            )
        
        self.client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)
        self._load_or_build_index()
        self._initialized = True
    
    def _read_file(self, path) -> str:
        """Чтение файла."""
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            return ""
    
    def _chunk_text(self, text: str, max_words: int = 300, overlap: int = 40) -> List[str]:
        """Разбивка текста на чанки."""
        words = text.split()
        chunks = []
        i = 0
        
        while i < len(words):
            chunk_words = words[i:i + max_words]
            if not chunk_words:
                break
            chunks.append(" ".join(chunk_words))
            i += max_words - overlap
        
        return [c for c in chunks if c.strip()]
    
    def _embed_batch(self, texts: List[str]) -> np.ndarray:
        """Получить эмбеддинги для текстов."""
        start = time.time()
        try:
            response = self.client.embeddings.create(model=EMBED_MODEL, input=texts)
            duration = time.time() - start
            
            # Трекинг производительности
            if monitor:
                monitor.track_openai_call(duration, "embeddings", success=True)
            
            return np.array([d.embedding for d in response.data], dtype="float32")
        except Exception as e:
            duration = time.time() - start
            if monitor:
                monitor.track_openai_call(duration, "embeddings", success=False)
                monitor.track_api_error("embeddings_error", str(e), 0)
            raise
    
    def _build_index(self):
        """Построить FAISS индекс."""
        # Читаем файлы
        plan_md = self._read_file(PLAN_MD_PATH)
        faq_md = self._read_file(FAQ_MD_PATH)
        
        if not plan_md and not faq_md:
            print("⚠️ Файлы plan.md и faq.md не найдены. Создайте их в папке data/")
            self.docs = []
            self.index = None
            return
        
        # Разбиваем на чанки
        plan_chunks = self._chunk_text(plan_md)
        faq_chunks = self._chunk_text(faq_md)
        
        self.docs = (
            [{"tag": "plan", "text": c} for c in plan_chunks] +
            [{"tag": "faq", "text": c} for c in faq_chunks]
        )
        
        if not self.docs:
            self.index = None
            return
        
        # Получаем эмбеддинги батчами
        batch_size = 32
        vectors = []
        
        for i in range(0, len(self.docs), batch_size):
            batch_texts = [d["text"] for d in self.docs[i:i + batch_size]]
            batch_vectors = self._embed_batch(batch_texts)
            vectors.append(batch_vectors)
            time.sleep(0.05)  # Rate limiting
        
        V = np.vstack(vectors)
        faiss.normalize_L2(V)
        
        # Создаём индекс
        self.index = faiss.IndexFlatIP(V.shape[1])
        self.index.add(V)
        
        # Сохраняем
        faiss.write_index(self.index, str(INDEX_PATH))
        with open(META_PATH, "wb") as f:
            pickle.dump(self.docs, f)
        
        print(f"✅ FAISS индекс построен: {self.index.ntotal} документов")
    
    def _load_or_build_index(self):
        """Загрузить или построить индекс."""
        if INDEX_PATH.exists() and META_PATH.exists():
            try:
                self.index = faiss.read_index(str(INDEX_PATH))
                with open(META_PATH, "rb") as f:
                    self.docs = pickle.load(f)
                print(f"✅ FAISS индекс загружен: {self.index.ntotal} документов")
                return
            except Exception as e:
                print(f"⚠️ Ошибка загрузки индекса: {e}")
        
        self._build_index()
    
    def semantic_search(self, query: str, k: int = 6) -> List[str]:
        """Семантический поиск по индексу."""
        self._ensure_initialized()
        
        if not self.index or not self.docs:
            return []
        
        query_vec = self._embed_batch([query])
        faiss.normalize_L2(query_vec)
        
        D, I = self.index.search(query_vec, k)
        
        results = []
        for idx in I[0]:
            if 0 <= idx < len(self.docs):
                results.append(self.docs[idx]["text"])
        
        return results
    
    def keyword_fallback(self, query: str, top: int = 3) -> List[str]:
        """Ключевой фоллбэк для поиска с улучшенной обработкой опечаток."""
        plan_md = self._read_file(PLAN_MD_PATH)
        faq_md = self._read_file(FAQ_MD_PATH)
        
        combined = plan_md + "\n\n" + faq_md
        paragraphs = re.split(r"\n\s*\n", combined)
        
        # Нормализуем запрос и извлекаем ключевые слова (от 3 символов)
        query_terms = set(re.findall(r"\w{3,}", query.lower()))
        
        scored = []
        for para in paragraphs:
            para_lower = para.lower()
            para_terms = set(re.findall(r"\w{3,}", para_lower))
            
            # Точное совпадение слов
            exact_score = len(query_terms & para_terms)
            
            # Нечеткое совпадение - ищем похожие слова (допускаем 1-2 различия)
            fuzzy_score = 0
            for qterm in query_terms:
                for pterm in para_terms:
                    # Если слова похожи (разница в длине <= 2 и много общих символов)
                    if abs(len(qterm) - len(pterm)) <= 2:
                        # Проверяем сколько символов совпадает
                        common_chars = sum(1 for a, b in zip(qterm, pterm) if a == b)
                        max_len = max(len(qterm), len(pterm))
                        similarity = common_chars / max_len
                        if similarity >= 0.7:  # 70% совпадение
                            fuzzy_score += 0.5
            
            # Также проверяем вхождение подстрок
            substring_score = sum(1 for qterm in query_terms if qterm in para_lower) * 1.5
            
            total_score = exact_score + fuzzy_score + substring_score
            scored.append((total_score, para))
        
        scored.sort(key=lambda x: x[0], reverse=True)
        return [p for s, p in scored[:top] if s > 0]
    
    def answer_query(self, query: str) -> str:
        """Ответить на вопрос пользователя."""
        self._ensure_initialized()
        
        # Ищем контекст (увеличил количество чанков для более полного ответа)
        context_chunks = self.semantic_search(query, k=10)
        
        # Фоллбэк на ключевые слова, если мало контекста
        if not context_chunks or sum(len(c) for c in context_chunks) < 200:
            context_chunks = self.keyword_fallback(query, top=5)
        
        if not context_chunks:
            return (
                "💭 У меня нет информации об этом.\n\n"
                "Если тебя интересуют конкретные аспекты питания или диеты, "
                "я с радостью помогу! Ты можешь задать более узкий вопрос, например, "
                "о планах питания, калорийности или питательных веществах.\n\n"
                "📅 Также ты можешь записаться на персональную консультацию к нутрициологу Алёне — "
                "нажми кнопку **«📅 Консультация»** в главном меню."
            )
        
        context = "\n\n---\n\n".join(context_chunks)
        
        # Генерируем ответ с трекингом
        start = time.time()
        try:
            response = self.client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"Контекст:\n{context}\n\nВопрос: {query}\n\nДай максимально полный и подробный ответ на основе предоставленного контекста. Включи все важные детали, этапы, списки и рекомендации из контекста."}
                ],
                temperature=0.3
            )
            duration = time.time() - start
            
            # Трекинг производительности
            if monitor:
                monitor.track_openai_call(duration, "chat_completion", success=True)
            
            return response.choices[0].message.content
        except Exception as e:
            duration = time.time() - start
            if monitor:
                monitor.track_openai_call(duration, "chat_completion", success=False)
                monitor.track_api_error("chat_error", str(e), 0)
            raise


# Глобальный экземпляр
rag = RAGSystem()

