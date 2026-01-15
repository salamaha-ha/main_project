"""Главный файл бота."""
import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, BotCommandScopeDefault
from aiogram.fsm.storage.memory import MemoryStorage

# Попытка использовать uvloop на *nix системах
try:
    import uvloop
    asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
except ImportError:
    pass

from config import BOT_TOKEN
from middlewares import SoftAntiAbuseMiddleware
from handlers import (
    start_router,
    tests_router,
    kbzhu_router,
    debq_router,
    plans_router,
    faq_router,
    profile_router,
    consultation_router,
    admin_router,
)


async def main():
    """Запуск бота."""
    # Настройка логирования
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        stream=sys.stdout
    )
    
    logger = logging.getLogger(__name__)
    
    # Проверка токена
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не задан в .env файле!")
        return
    
    # Создание бота и диспетчера
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # FSM storage с увеличенным временем жизни сессии (данные хранятся до перезапуска бота)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Подключаем middleware для детектирования хамства
    dp.message.middleware(SoftAntiAbuseMiddleware())
    
    # Регистрация роутеров (порядок важен!)
    dp.include_router(admin_router)  # Админ первым
    dp.include_router(start_router)
    dp.include_router(tests_router)
    dp.include_router(kbzhu_router)
    dp.include_router(debq_router)
    dp.include_router(plans_router)
    dp.include_router(profile_router)
    dp.include_router(consultation_router)
    dp.include_router(faq_router)  # FAQ последним, т.к. ловит любой текст
    
    # Устанавливаем кнопку Menu для обычных пользователей
    await bot.set_my_commands([
        BotCommand(command="start", description="🌿 Главное меню")
    ], scope=BotCommandScopeDefault())
    
    # Устанавливаем команды для админа
    from aiogram.types import BotCommandScopeChat
    from config import ADMIN_CHAT_ID
    if ADMIN_CHAT_ID:
        try:
            await bot.set_my_commands([
                BotCommand(command="start", description="🌿 Главное меню"),
                BotCommand(command="admin", description="🔧 Админ-панель"),
                BotCommand(command="stats", description="📊 Статистика"),
                BotCommand(command="users", description="👥 Список пользователей"),
                BotCommand(command="broadcast", description="📢 Рассылка"),
            ], scope=BotCommandScopeChat(chat_id=int(ADMIN_CHAT_ID)))
        except Exception as e:
            logger.warning(f"Не удалось установить команды для админа: {e}")
    
    logger.info("🚀 Бот запускается...")
    
    try:
        # Удаляем вебхуки и запускаем polling
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")

