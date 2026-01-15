"""Админские хендлеры для управления ботом."""
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from datetime import datetime, timedelta

from config import ADMIN_CHAT_ID, DEV_ADMIN_ID
from database import storage
from utils.performance import monitor

router = Router()


class BroadcastStates(StatesGroup):
    """Состояния для рассылки."""
    waiting_for_message = State()


def admin_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура админ-панели."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
            [InlineKeyboardButton(text="⚡️ Производительность", callback_data="admin_performance")],
            [InlineKeyboardButton(text="👥 Список пользователей", callback_data="admin_users")],
            [InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_broadcast")],
        ]
    )


def is_admin(user_id: int) -> bool:
    """Проверка админских прав (для разработчика)."""
    return str(user_id) == str(DEV_ADMIN_ID)


def is_notification_chat(chat_id: int) -> bool:
    """Проверка что это чат для уведомлений о пользователях."""
    return str(chat_id) == str(ADMIN_CHAT_ID)


@router.message(Command("admin"))
async def admin_panel(message: Message):
    """Админ-панель."""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У тебя нет доступа к админ-панели")
        return
    
    await message.answer(
        "🔧 <b>Админ-панель</b>\n\n"
        "Выбери действие:",
        reply_markup=admin_keyboard(),
        parse_mode="HTML"
    )


@router.message(Command("stats"))
async def admin_stats_cmd(message: Message):
    """Статистика (команда)."""
    if not is_admin(message.from_user.id):
        return
    
    await show_stats(message)


@router.callback_query(F.data == "admin_stats")
async def admin_stats_callback(callback):
    """Статистика (callback)."""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    await callback.answer()
    await show_stats(callback.message)


@router.callback_query(F.data == "admin_performance")
async def admin_performance_callback(callback):
    """Производительность (callback)."""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    await callback.answer()
    stats_msg = monitor.format_stats_message()
    await callback.message.answer(
        stats_msg,
        reply_markup=admin_keyboard(),
        parse_mode="Markdown"
    )


@router.message(Command("performance"))
async def admin_performance_cmd(message: Message):
    """Производительность (команда)."""
    if not is_admin(message.from_user.id):
        return
    
    stats_msg = monitor.format_stats_message()
    await message.answer(
        stats_msg,
        reply_markup=admin_keyboard(),
        parse_mode="Markdown"
    )


async def show_stats(message: Message):
    """Показать статистику."""
    all_data = await storage._load()
    users_data = all_data.get("users", all_data)  # Совместимость со старой структурой
    total_users = len(users_data)
    
    # Считаем активность
    now = datetime.now()
    day_ago = now - timedelta(days=1)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)
    
    new_day = 0
    new_week = 0
    new_month = 0
    
    users_with_kbzhu = 0
    total_plans = 0
    debq_completed = 0
    
    for user_id, user_data in users_data.items():
        # Проверяем наличие КБЖУ
        if user_data.get("kbzhu"):
            users_with_kbzhu += 1
        
        # Считаем планы
        plans_history = user_data.get("plans_history", [])
        total_plans += len(plans_history)
        
        # Проверяем тест пищевого поведения
        if user_data.get("debq"):
            debq_completed += 1
        
        # Считаем новых пользователей (по первому плану или КБЖУ)
        # Примерная оценка, т.к. нет поля created_at
        # Можем считать по наличию данных
    
    # Среднее кол-во планов на пользователя
    avg_plans = round(total_plans / total_users, 1) if total_users > 0 else 0
    
    stats_text = (
        f"📊 <b>Статистика бота</b>\n\n"
        f"👥 <b>Пользователи:</b>\n"
        f"  • Всего: {total_users}\n"
        f"  • Заполнили КБЖУ: {users_with_kbzhu}\n"
        f"  • Прошли DEBQ: {debq_completed}\n\n"
        f"🌱 <b>Рационы:</b>\n"
        f"  • Всего создано: {total_plans}\n"
        f"  • Среднее на пользователя: {avg_plans}\n\n"
        f"📅 <b>Дата формирования:</b> {now.strftime('%d.%m.%Y %H:%M')}"
    )
    
    await message.answer(
        stats_text,
        reply_markup=admin_keyboard(),
        parse_mode="HTML"
    )


@router.message(Command("users"))
async def admin_users_cmd(message: Message):
    """Список пользователей (команда)."""
    if not is_admin(message.from_user.id):
        return
    
    await show_users_list(message)


@router.callback_query(F.data == "admin_users")
async def admin_users_callback(callback):
    """Список пользователей (callback)."""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    await callback.answer()
    await show_users_list(callback.message)


async def show_users_list(message: Message):
    """Показать список пользователей."""
    all_data = await storage._load()
    users_data = all_data.get("users", all_data)  # Совместимость со старой структурой
    
    if not users_data:
        await message.answer(
            "👥 Пользователей пока нет",
            reply_markup=admin_keyboard()
        )
        return
    
    # Сортируем по ID
    sorted_users = sorted(users_data.items(), key=lambda x: int(x[0]))
    
    users_text = "👥 <b>Список пользователей:</b>\n\n"
    
    for user_id, user_data in sorted_users[:50]:  # Первые 50
        name = user_data.get("name", "Без имени")
        username = user_data.get("username", "")
        has_kbzhu = "✅" if user_data.get("kbzhu") else "❌"
        plans_count = len(user_data.get("plans_history", []))
        
        user_link = f"@{username}" if username else user_id
        
        users_text += (
            f"• {name} ({user_link})\n"
            f"  ID: <code>{user_id}</code> | КБЖУ: {has_kbzhu} | Планов: {plans_count}\n\n"
        )
    
    total = len(users_data)
    if total > 50:
        users_text += f"\n<i>Показаны первые 50 из {total}</i>"
    
    # Разбиваем на несколько сообщений если слишком длинное
    max_length = 4000
    if len(users_text) > max_length:
        parts = [users_text[i:i+max_length] for i in range(0, len(users_text), max_length)]
        for part in parts[:-1]:
            await message.answer(part, parse_mode="HTML")
        await message.answer(parts[-1], reply_markup=admin_keyboard(), parse_mode="HTML")
    else:
        await message.answer(users_text, reply_markup=admin_keyboard(), parse_mode="HTML")


@router.message(Command("user"))
async def admin_user_info(message: Message):
    """Информация о пользователе."""
    if not is_admin(message.from_user.id):
        return
    
    # Парсим user_id из команды
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(
            "❌ Использование: /user <user_id>\n"
            "Пример: /user 123456789"
        )
        return
    
    try:
        user_id = int(args[1])
    except ValueError:
        await message.answer("❌ Неверный формат ID пользователя")
        return
    
    user = await storage.get_user(user_id)
    
    if not user or not user.get("name"):
        await message.answer(f"❌ Пользователь {user_id} не найден")
        return
    
    # Формируем информацию
    name = user.get("name", "Без имени")
    username = user.get("username", "не указан")
    
    info_text = (
        f"👤 <b>Информация о пользователе</b>\n\n"
        f"<b>ID:</b> <code>{user_id}</code>\n"
        f"<b>Имя:</b> {name}\n"
        f"<b>Username:</b> @{username if username else 'нет'}\n\n"
    )
    
    # КБЖУ
    kbzhu = user.get("kbzhu")
    if kbzhu:
        target = user.get("target", {})
        goal_name = target.get("goal_name", "не указана")
        kcal = target.get("kcal", kbzhu.get("tdee", "н/д"))
        
        info_text += (
            f"📊 <b>КБЖУ:</b>\n"
            f"  • BMR: {kbzhu.get('bmr', 'н/д')} ккал\n"
            f"  • TDEE: {kbzhu.get('tdee', 'н/д')} ккал\n"
            f"  • Цель: {goal_name} ({kcal} ккал)\n\n"
        )
    else:
        info_text += "📊 <b>КБЖУ:</b> не заполнено\n\n"
    
    # DEBQ
    debq = user.get("debq")
    if debq:
        info_text += (
            f"🍃 <b>Пищевое поведение (DEBQ):</b>\n"
            f"  • Ограничительное: {debq.get('restrictive', 'н/д')}\n"
            f"  • Эмоциональное: {debq.get('emotional', 'н/д')}\n"
            f"  • Экстернальное: {debq.get('external', 'н/д')}\n\n"
        )
    else:
        info_text += "🍃 <b>Пищевое поведение:</b> тест не пройден\n\n"
    
    # Рационы
    plans_history = user.get("plans_history", [])
    info_text += f"🌱 <b>Рационы:</b> создано {len(plans_history)}\n"
    
    # Любимые рационы
    favorites = user.get("favorites", [])
    if favorites:
        info_text += f"💚 <b>Любимые:</b> {len(favorites)}\n"
    
    await message.answer(info_text, parse_mode="HTML")


@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_callback(callback, state: FSMContext):
    """Начало рассылки."""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    await callback.answer()
    await state.set_state(BroadcastStates.waiting_for_message)
    
    await callback.message.answer(
        "📢 <b>Рассылка сообщений</b>\n\n"
        "Отправьте сообщение, которое нужно разослать всем пользователям.\n"
        "Можно использовать HTML-разметку.\n\n"
        "Для отмены отправьте /cancel",
        parse_mode="HTML"
    )


@router.message(Command("broadcast"))
async def admin_broadcast_cmd(message: Message, state: FSMContext):
    """Рассылка (команда)."""
    if not is_admin(message.from_user.id):
        return
    
    await state.set_state(BroadcastStates.waiting_for_message)
    
    await message.answer(
        "📢 <b>Рассылка сообщений</b>\n\n"
        "Отправьте сообщение, которое нужно разослать всем пользователям.\n"
        "Можно использовать HTML-разметку.\n\n"
        "Для отмены отправьте /cancel",
        parse_mode="HTML"
    )


@router.message(BroadcastStates.waiting_for_message, Command("cancel"))
async def broadcast_cancel(message: Message, state: FSMContext):
    """Отмена рассылки."""
    await state.clear()
    await message.answer("❌ Рассылка отменена")


@router.message(BroadcastStates.waiting_for_message)
async def broadcast_send(message: Message, state: FSMContext):
    """Отправка рассылки."""
    if not is_admin(message.from_user.id):
        return
    
    broadcast_text = message.html_text
    all_data = await storage._load()
    users_data = all_data.get("users", all_data)  # Совместимость со старой структурой
    
    if not users_data:
        await message.answer("❌ Нет пользователей для рассылки")
        await state.clear()
        return
    
    # Подтверждение
    confirm_text = (
        f"📢 <b>Подтверждение рассылки</b>\n\n"
        f"Будет отправлено <b>{len(users_data)}</b> пользователям:\n\n"
        f"<i>{broadcast_text[:200]}...</i>\n\n"
        f"Для подтверждения отправьте <code>ДА</code>\n"
        f"Для отмены отправьте /cancel"
    )
    
    await state.update_data(broadcast_text=broadcast_text)
    await message.answer(confirm_text, parse_mode="HTML")


@router.message(BroadcastStates.waiting_for_message, F.text == "ДА")
async def broadcast_confirm(message: Message, state: FSMContext):
    """Подтверждение рассылки."""
    if not is_admin(message.from_user.id):
        return
    
    data = await state.get_data()
    broadcast_text = data.get("broadcast_text")
    
    if not broadcast_text:
        await message.answer("❌ Ошибка: текст рассылки не найден")
        await state.clear()
        return
    
    all_data = await storage._load()
    users_data = all_data.get("users", all_data)  # Совместимость со старой структурой
    
    status_msg = await message.answer("⏳ Рассылка началась...")
    
    success = 0
    failed = 0
    
    for user_id in users_data.keys():
        try:
            await message.bot.send_message(
                chat_id=int(user_id),
                text=broadcast_text,
                parse_mode="HTML"
            )
            success += 1
        except Exception as e:
            failed += 1
            print(f"Ошибка отправки пользователю {user_id}: {e}")
    
    await status_msg.edit_text(
        f"✅ <b>Рассылка завершена!</b>\n\n"
        f"Успешно: {success}\n"
        f"Ошибок: {failed}",
        parse_mode="HTML"
    )
    
    await state.clear()

