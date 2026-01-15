"""Хендлеры для FAQ (RAG)."""
import re
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.types import Message

from services import rag
from keyboards import main_menu
from utils import log_user_message, log_bot_response
from utils.performance import track_performance

router = Router()


def clean_markdown(text: str) -> str:
    """Очистить markdown для корректного отображения в Telegram."""
    # Заменяем #### заголовки на жирный текст (4 решетки)
    text = re.sub(r'^#### (.+)$', r'**\1**', text, flags=re.MULTILINE)
    # Заменяем ### заголовки на жирный текст (3 решетки)
    text = re.sub(r'^### (.+)$', r'**\1**', text, flags=re.MULTILINE)
    # Заменяем ## заголовки на жирный текст (2 решетки)
    text = re.sub(r'^## (.+)$', r'**\1**', text, flags=re.MULTILINE)
    # Заменяем # заголовки на жирный текст (1 решетка)
    text = re.sub(r'^# (.+)$', r'**\1**', text, flags=re.MULTILINE)
    return text


@router.message(F.text == "❓ Задать вопрос")
async def faq_prompt(message: Message):
    """Приглашение задать вопрос."""
    await message.answer(
        "💬 Задай вопрос по питанию или все, что ты хочешь знать о твоём нутрициологе Алёне",
        reply_markup=main_menu()
    )


@router.message(StateFilter(None), F.text)
@track_performance("faq_question")
async def faq_answer(message: Message):
    """Ответ на вопрос через RAG."""
    question = message.text.strip()
    
    # Игнорируем кнопки меню и команды
    if question.startswith("/"):
        return
    
    menu_buttons = {
        "🌿 КБЖУ", "🍃 Пищевое поведение", "🌱 Рационы", 
        "❓ Задать вопрос", "🪴 Личный кабинет", "✨ Подписка", 
        "🏡 Главное меню", "🧪 Тесты", "📋 Мои данные", "💚 Любимые рационы",
        "📅 Консультация", "👩‍⚕️ О нутрициологе", "Мужской", "Женский", "✅ Да", "Да"
    }
    
    if question in menu_buttons:
        return
    
    # Проверяем запросы к функциям бота
    question_lower = question.lower()
    
    # Любимые рационы
    if any(word in question_lower for word in ["любим", "сохранен", "избранн"]) and "рацион" in question_lower:
        await message.answer(
            "💚 Чтобы посмотреть твои любимые рационы:\n\n"
            "1. Нажми кнопку **«🪴 Личный кабинет»** в главном меню\n"
            "2. Затем выбери **«💚 Любимые рационы»**\n\n"
            "Там ты найдёшь все сохранённые планы питания!",
            reply_markup=main_menu(),
            parse_mode="Markdown"
        )
        return
    
    # Мои данные / профиль
    if any(word in question_lower for word in ["мои данны", "профил", "мои результат", "мои показател"]):
        await message.answer(
            "📋 Чтобы посмотреть твои данные:\n\n"
            "1. Нажми кнопку **«🪴 Личный кабинет»** в главном меню\n"
            "2. Затем выбери **«📋 Мои данные»**\n\n"
            "Там ты увидишь свой профиль, результаты тестов, КБЖУ и другую информацию!",
            reply_markup=main_menu(),
            parse_mode="Markdown"
        )
        return
    
    # Консультация
    if any(word in question_lower for word in ["консультац", "записа", "запис на прием"]):
        await message.answer(
            "📅 Чтобы записаться на консультацию:\n\n"
            "Нажми кнопку **«📅 Консультация»** в главном меню.\n\n"
            "Я с радостью помогу тебе разобраться в вопросах питания персонально!",
            reply_markup=main_menu(),
            parse_mode="Markdown"
        )
        return
    
    # Логируем вопрос
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name or "пользователь"
    await log_user_message(message.bot, user_id, username, f"FAQ: {question}")
    
    # Показываем статус "печатает"
    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
    
    # Получаем ответ через RAG
    answer = rag.answer_query(question)
    
    # Очищаем markdown для корректного отображения
    answer = clean_markdown(answer)
    
    # Отправляем ответ
    await message.answer(
        answer,
        reply_markup=main_menu(),
        parse_mode="Markdown"
    )
    
    # Логируем ответ
    await log_bot_response(message.bot, user_id, username, f"FAQ ответ: {answer[:100]}...")

