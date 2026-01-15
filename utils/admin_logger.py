"""Логирование в приватный админ-чат."""
import logging
from aiogram import Bot
from config import ADMIN_CHAT_ID

logger = logging.getLogger(__name__)


async def log_to_admin(bot: Bot, message: str):
    """
    Отправить лог в админ-чат.
    
    Args:
        bot: Экземпляр бота
        message: Сообщение для логирования
    """
    # Временно отключено - раскомментируй когда настроишь ADMIN_CHAT_ID в .env
    return
    
    if not ADMIN_CHAT_ID:
        logger.warning("ADMIN_CHAT_ID не задан, логирование в чат отключено")
        return
    
    try:
        await bot.send_message(chat_id=ADMIN_CHAT_ID, text=message, parse_mode=None)
    except Exception as e:
        logger.error(f"Ошибка отправки лога в админ-чат: {e}")


async def log_user_message(bot: Bot, user_id: int, username: str, text: str):
    """Залогировать сообщение пользователя."""
    message = f"👤 Пользователь @{username} (ID: {user_id}):\n{text}"
    await log_to_admin(bot, message)


async def log_bot_response(bot: Bot, user_id: int, username: str, text: str):
    """Залогировать ответ бота."""
    message = f"🤖 Ответ для @{username} (ID: {user_id}):\n{text}"
    await log_to_admin(bot, message)


async def log_subscription_event(bot: Bot, user_id: int, username: str, event: str):
    """Залогировать событие подписки."""
    message = f"💳 Подписка @{username} (ID: {user_id}): {event}"
    await log_to_admin(bot, message)


async def log_error(bot: Bot, error: str):
    """Залогировать ошибку."""
    message = f"⚠️ ОШИБКА:\n{error}"
    await log_to_admin(bot, message)

