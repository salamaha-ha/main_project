"""Хендлеры для меню тестов."""
from aiogram import Router, F
from aiogram.types import Message

from keyboards import tests_menu

router = Router()


@router.message(F.text == "🧪 Тесты")
async def tests_menu_handler(message: Message):
    """Открыть меню тестов."""
    await message.answer(
        "🧪 Тесты\n\nВыбери тест:",
        reply_markup=tests_menu()
    )

