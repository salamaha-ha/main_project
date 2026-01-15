"""
Мониторинг производительности бота
"""
import time
import logging
from datetime import datetime
from functools import wraps
from typing import Dict, List, Optional
from collections import deque


class PerformanceMonitor:
    """Отслеживание производительности и метрик бота."""
    
    def __init__(self, max_history: int = 100):
        self.max_history = max_history
        
        # Метрики времени выполнения
        self.response_times: deque = deque(maxlen=max_history)
        self.openai_times: deque = deque(maxlen=max_history)
        self.embedding_times: deque = deque(maxlen=max_history)
        
        # Счётчики ошибок
        self.errors: Dict[str, int] = {}
        self.api_errors: List[Dict] = []
        
        # Активные запросы
        self.active_requests = 0
        self.max_concurrent = 0
        
        self.logger = logging.getLogger("performance")
    
    def track_request_start(self):
        """Начало обработки запроса."""
        self.active_requests += 1
        if self.active_requests > self.max_concurrent:
            self.max_concurrent = self.active_requests
            if self.active_requests > 5:
                self.logger.warning(
                    f"⚠️ Высокая нагрузка! Одновременных запросов: {self.active_requests}"
                )
    
    def track_request_end(self):
        """Конец обработки запроса."""
        self.active_requests = max(0, self.active_requests - 1)
    
    def track_response_time(self, duration: float, request_type: str = "general"):
        """Записать время ответа."""
        self.response_times.append({
            "duration": duration,
            "type": request_type,
            "timestamp": datetime.now()
        })
        
        # Алерт если очень долго
        if duration > 10:
            self.logger.warning(
                f"🐌 Медленный ответ! {request_type}: {duration:.2f}s"
            )
    
    def track_openai_call(self, duration: float, call_type: str, success: bool = True):
        """Записать вызов OpenAI API."""
        self.openai_times.append({
            "duration": duration,
            "type": call_type,
            "success": success,
            "timestamp": datetime.now()
        })
        
        if not success:
            self.errors[call_type] = self.errors.get(call_type, 0) + 1
        
        # Алерт если API тормозит
        if duration > 15:
            self.logger.warning(
                f"🐢 Медленный OpenAI API! {call_type}: {duration:.2f}s"
            )
    
    def track_api_error(self, error_type: str, error_msg: str, user_id: int):
        """Записать ошибку API."""
        error_data = {
            "type": error_type,
            "message": error_msg,
            "user_id": user_id,
            "timestamp": datetime.now()
        }
        self.api_errors.append(error_data)
        self.errors[error_type] = self.errors.get(error_type, 0) + 1
        
        self.logger.error(
            f"❌ API Error [{error_type}] for user {user_id}: {error_msg}"
        )
    
    def get_stats(self) -> Dict:
        """Получить статистику."""
        if not self.response_times:
            return {
                "status": "No data yet",
                "active_requests": self.active_requests
            }
        
        # Средние времена
        avg_response = sum(r["duration"] for r in self.response_times) / len(self.response_times)
        
        avg_openai = 0
        if self.openai_times:
            avg_openai = sum(r["duration"] for r in self.openai_times) / len(self.openai_times)
        
        # Последние N медленных запросов
        slow_requests = [r for r in self.response_times if r["duration"] > 5]
        
        return {
            "active_requests": self.active_requests,
            "max_concurrent": self.max_concurrent,
            "avg_response_time": f"{avg_response:.2f}s",
            "avg_openai_time": f"{avg_openai:.2f}s",
            "total_requests": len(self.response_times),
            "slow_requests_count": len(slow_requests),
            "errors": dict(self.errors),
            "recent_errors": self.api_errors[-10:] if self.api_errors else []
        }
    
    def format_stats_message(self) -> str:
        """Форматированное сообщение со статистикой."""
        stats = self.get_stats()
        
        if stats.get("status") == "No data yet":
            return "📊 Статистика производительности:\n\nПока нет данных"
        
        msg = "📊 **Статистика производительности:**\n\n"
        msg += f"🔄 Активных запросов: {stats['active_requests']}\n"
        msg += f"📈 Макс. одновременно: {stats['max_concurrent']}\n"
        msg += f"⏱ Среднее время ответа: {stats['avg_response_time']}\n"
        msg += f"🤖 Среднее время OpenAI: {stats['avg_openai_time']}\n"
        msg += f"📦 Всего запросов: {stats['total_requests']}\n"
        msg += f"🐌 Медленных (>5s): {stats['slow_requests_count']}\n"
        
        if stats['errors']:
            msg += f"\n⚠️ **Ошибки:**\n"
            for error_type, count in stats['errors'].items():
                msg += f"  • {error_type}: {count}\n"
        
        return msg


# Глобальный экземпляр
monitor = PerformanceMonitor()


def track_performance(func_type: str = "general"):
    """Декоратор для отслеживания производительности функций."""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            monitor.track_request_start()
            start_time = time.time()
            
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                monitor.track_response_time(duration, func_type)
                return result
            except Exception as e:
                duration = time.time() - start_time
                monitor.track_response_time(duration, f"{func_type}_error")
                raise
            finally:
                monitor.track_request_end()
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            monitor.track_request_start()
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                monitor.track_response_time(duration, func_type)
                return result
            except Exception as e:
                duration = time.time() - start_time
                monitor.track_response_time(duration, f"{func_type}_error")
                raise
            finally:
                monitor.track_request_end()
        
        # Определяем async или sync
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    
    return decorator

