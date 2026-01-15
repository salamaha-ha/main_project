"""Хендлер записи на консультацию."""
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message

from config import ADMIN_CHAT_ID
from database import storage
from keyboards import main_menu

router = Router()


class ConsultationStates(StatesGroup):
    """Состояния для записи на консультацию."""
    waiting_for_message = State()


@router.message(F.text.in_(["📅 Записаться на консультацию", "📅 Консультация", "Консультация"]))
async def request_consultation(message: Message, state: FSMContext):
    """Начало записи на консультацию."""
    await state.set_state(ConsultationStates.waiting_for_message)
    
    await message.answer(
        "Вы можешь записаться на индивидуальную консультацию к Алёне Дмитриевой.\n\n"
        "Напиши тему и удобные для тебя диапазоны дат/времени. "
        "Если есть дополнительные нюансы — добавьте их сразу 🌿"
    )


@router.message(ConsultationStates.waiting_for_message)
async def send_consultation_request(message: Message, state: FSMContext):
    """Отправка заявки на консультацию админу."""
    user_id = message.from_user.id
    user = await storage.get_user(user_id)
    user_name = user.get("name") or message.from_user.first_name or "Пользователь"
    username = message.from_user.username
    user_message = message.text
    
    # Формируем ссылку на пользователя
    if username:
        user_link = f"@{username}"
    else:
        user_link = f'<a href="tg://user?id={user_id}">{user_name}</a>'
    
    # Экранируем HTML в тексте пользователя
    from html import escape
    user_message_safe = escape(user_message)
    user_name_safe = escape(user_name)
    
    # Формируем сообщение для админа
    admin_message = (
        f"📅 <b>Пользователь хочет записаться на консультацию к Алёне.</b>\n\n"
        f"👤 <b>Имя:</b> {user_name_safe}\n"
        f"💬 <b>Контакт:</b> {user_link}\n"
        f"🆔 <b>User ID:</b> {user_id}\n\n"
        f"📝 <b>Сообщение:</b>\n{user_message_safe}"
    )
    
    # Добавляем данные пользователя, если они есть
    if user.get("kbzhu"):
        kbzhu = user["kbzhu"]
        target = user.get("target", {})
        admin_message += (
            f"\n\n📊 <b>Данные пользователя:</b>\n"
            f"🎯 Цель: {target.get('goal_name', 'не указана')}\n"
            f"📈 КБЖУ: {target.get('kcal', kbzhu.get('tdee', 'н/д'))} ккал"
        )
    
    try:
        # Отправляем админу
        await message.bot.send_message(
            chat_id=int(ADMIN_CHAT_ID),
            text=admin_message,
            parse_mode="HTML"
        )
        
        # Подтверждаем пользователю
        await message.answer(
            "✅ Твоя заявка отправлена Алёне. Она свяжется с тобой в ближайшее время 💚",
            reply_markup=main_menu()
        )
    except Exception as e:
        print(f"Ошибка отправки заявки на консультацию: {e}")
        await message.answer(
            "❌ Произошла ошибка при отправке заявки.\n"
            "Пожалуйста, попробуйте позже.",
            reply_markup=main_menu()
        )
    
    await state.clear()

