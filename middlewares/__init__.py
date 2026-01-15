"""
Middleware для мягкого детектирования хамства без блокировки FSM
"""
import logging
from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import Message

from utils.antiabuse_detector import classify_abuse


class SoftAntiAbuseMiddleware(BaseMiddleware):
    """
    Мягкая middleware для предупреждения о хамстве.
    НЕ блокирует FSM, только добавляет флаг и показывает предупреждение.
    Предупреждает КАЖДЫЙ РАЗ при обнаружении хамства.
    """
    
    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: Dict[str, Any]
    ) -> Any:
        # интересуют только текстовые сообщения
        abuse_level = None
        if event.text:
            abuse_level = classify_abuse(event.text)
            data["abuse_level"] = abuse_level  # флаг для хендлеров
            
            if abuse_level in {"mild", "severe"}:
                uid = event.from_user.id
                # Логируем
                logging.warning(
                    f"⚠️ Abuse detected [{abuse_level}] from user {uid}: '{event.text[:50]}'"
                )
        
        # ВАЖНО: сначала пропускаем через основной хендлер (FSM и т.д.)
        result = await handler(event, data)
        
        # ПОСЛЕ обработки отправляем предупреждение (если было хамство)
        if abuse_level in {"mild", "severe"}:
            try:
                await event.answer(
                    "⚠️ Пожалуйста, давай без оскорблений — так быстрее решим вопрос 💚"
                )
            except Exception as e:
                logging.error(f"Failed to send abuse warning: {e}")
        
        return result

