"""Хендлеры для DEBQ теста."""
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message

from database import storage
from services import get_question, calculate_results, get_total_questions
from keyboards import main_menu
from utils import log_user_message, log_bot_response

router = Router()


class DebqStates(StatesGroup):
    """Состояния для DEBQ теста."""
    answering = State()


@router.message(F.text == "🍃 Пищевое поведение")
async def debq_start(message: Message, state: FSMContext):
    """Начало DEBQ теста."""
    total = get_total_questions()
    
    # Инициализируем состояние
    await state.set_state(DebqStates.answering)
    await state.update_data(
        q_index=0,
        scores={"restrained": 0, "emotional": 0, "external": 0}
    )
    
    # Первый вопрос
    question_text, _ = get_question(0)
    
    await message.answer(
        f"🍃 **Тест пищевого поведения**\n\n"
        f"Ответьте на {total} вопросов, оценивая каждый от **1** до **5**:\n"
        f"1 — никогда/редко, 5 — очень часто/всегда\n\n"
        f"**Вопрос 1/{total}:**\n{question_text}",
        reply_markup=main_menu(),
        parse_mode="Markdown"
    )


@router.message(DebqStates.answering, F.text.in_({"1", "2", "3", "4", "5"}))
async def debq_answer(message: Message, state: FSMContext):
    """Обработка ответа на вопрос."""
    data = await state.get_data()
    q_index = data["q_index"]
    scores = data["scores"]
    
    # Получаем текущий вопрос и тип шкалы
    _, scale = get_question(q_index)
    
    # Записываем ответ
    scores[scale] += int(message.text)
    
    # Переходим к следующему вопросу
    q_index += 1
    total = get_total_questions()
    
    if q_index >= total:
        # Тест завершён, считаем результаты
        results = calculate_results(scores)
        
        # Сохраняем в БД
        user_id = message.from_user.id
        await storage.save_debq_progress(user_id, results)
        
        # Отправляем результаты
        await message.answer(
            f"✨ **Тест завершён!**\n\n"
            f"{results['interpretation']}\n\n"
            f"💚 **Твои баллы:**\n"
            f"🌿 Ограничительный: {results['averages']['restrained']:.1f}/5\n"
            f"🍃 Эмоциогенный: {results['averages']['emotional']:.1f}/5\n"
            f"🌱 Экстернальный: {results['averages']['external']:.1f}/5",
            reply_markup=main_menu(),
            parse_mode="Markdown"
        )
        
        # Логируем
        username = message.from_user.username or message.from_user.first_name or "пользователь"
        high_types_str = ", ".join(results.get('high_types', [])) if results.get('high_types') else "без выраженных типов"
        await log_bot_response(
            message.bot, user_id, username,
            f"DEBQ завершён: {high_types_str}"
        )
        
        await state.clear()
    else:
        # Следующий вопрос
        question_text, _ = get_question(q_index)
        
        await state.update_data(q_index=q_index, scores=scores)
        
        await message.answer(
            f"**Вопрос {q_index + 1}/{total}:**\n{question_text}",
            parse_mode="Markdown"
        )


@router.message(DebqStates.answering)
async def debq_invalid(message: Message):
    """Неверный ответ на вопрос."""
    await message.answer(
        "💭 Пожалуйста, отправьте число от 1 до 5."
    )

