"""Хендлеры для планов питания."""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, BufferedInputFile

from database import storage
from services import (
    meal_plans, 
    create_pdf, 
    create_shopping_list_pdf,
    generate_pdf_filename
)
from keyboards import choose_plan_duration, export_pdf_keyboard, main_menu
from utils import log_user_message, log_bot_response

router = Router()


@router.message(F.text == "🌱 Рационы")
async def plan_start(message: Message):
    """Начало выбора плана питания."""
    user_id = message.from_user.id
    user = await storage.get_user(user_id)
    
    # Проверяем подписку
    is_subscribed = await storage.is_subscribed(user_id)
    if not is_subscribed:
        await message.answer(
            "💭 твой пробный период закончился.\n\n"
            "Для получения планов питания необходима подписка.\n"
            "Нажми «✨ Подписка» для оформления.",
            reply_markup=main_menu()
        )
        return
    
    # Проверяем наличие КБЖУ и цели
    target = user.get("target")
    if not target:
        await message.answer(
            "💭 Чтобы получить план питания:\n\n"
            "🌿 Откройте «КБЖУ» и рассчитайте норму\n"
            "✨ Выбери цель — «Поддержание», «Дефицит» или «Набор»",
            reply_markup=main_menu()
        )
        return
    
    await message.answer(
        f"✨ Твоя цель: **{target['goal_name']}**\n"
        f"💚 ~{target['kcal']} ккал\n\n"
        f"Выбери длительность плана:",
        reply_markup=choose_plan_duration(),
        parse_mode="Markdown"
    )


@router.callback_query(F.data.startswith("plan:"))
async def plan_generate(callback: CallbackQuery):
    """Генерация плана питания."""
    user_id = callback.from_user.id
    duration = int(callback.data.split(":")[1])  # 1, 3 или 7
    
    user = await storage.get_user(user_id)
    target = user.get("target")
    
    if not target:
        await callback.message.answer(
            "⚠️ Сначала рассчитай КБЖУ и выбери цель.",
            reply_markup=main_menu()
        )
        await callback.answer()
        return
    
    # Генерируем план
    await callback.message.answer(
        f"🌿 Готовлю план на {duration} {'день' if duration == 1 else 'дня' if duration <= 4 else 'дней'}..."
    )
    
    target_kcal = target["kcal"]
    
    # Получаем историю предложенных комбинаций
    offered_combinations = await storage.get_offered_combinations(user_id)
    
    # Генерируем уникальный план
    plans_text, combination_hash = meal_plans.get_multi_day_plan(duration, target_kcal, offered_combinations)
    
    # Сохраняем хэш - пользователь увидел план, значит он использован
    await storage.add_offered_combination(user_id, combination_hash)
    
    # Сохраняем в историю
    await storage.add_plan_to_history(user_id, {
        "duration": duration,
        "kcal": target_kcal,
        "goal": target["goal_name"]
    })
    
    # Отправляем планы
    for i, plan_text in enumerate(plans_text, 1):
        # Ограничение Telegram на длину сообщения
        if len(plan_text) > 4000:
            # Разбиваем на части
            chunks = [plan_text[i:i+4000] for i in range(0, len(plan_text), 4000)]
            for chunk in chunks:
                await callback.message.answer(chunk, parse_mode="Markdown")
        else:
            await callback.message.answer(plan_text, parse_mode="Markdown")
    
    # Предлагаем экспорт в PDF
    await callback.message.answer(
        "✅ План готов!\n\n"
        "Хочешь сохранить его в PDF и получить список покупок для него?",
        reply_markup=export_pdf_keyboard()
    )
    
    # Логируем
    username = callback.from_user.username or callback.from_user.first_name or "пользователь"
    await log_bot_response(
        callback.bot, user_id, username,
        f"План питания на {duration} дней ({target_kcal} ккал)"
    )
    
    await callback.answer()


@router.callback_query(F.data == "export_pdf")
async def export_plan_pdf(callback: CallbackQuery):
    """Экспорт плана в PDF."""
    user_id = callback.from_user.id
    user = await storage.get_user(user_id)
    
    # Получаем последний план из истории
    history = await storage.get_plans_history(user_id)
    if not history:
        await callback.message.answer(
            "⚠️ Сначала создай план питания.",
            reply_markup=main_menu()
        )
        await callback.answer()
        return
    
    last_plan = history[-1]
    duration = last_plan["duration"]
    target_kcal = last_plan["kcal"]
    
    # Получаем последнюю комбинацию для экспорта того же плана
    offered_combinations = await storage.get_offered_combinations(user_id)
    
    # Генерируем тот же план (игнорируем хэш)
    plans_text, _ = meal_plans.get_multi_day_plan(duration, target_kcal, offered_combinations)
    
    # Создаём PDF
    await callback.message.answer("📄 Создаю PDF...")
    
    user_name = callback.from_user.first_name or "Пользователь"
    kbzhu_info = {
        **user.get("kbzhu", {}),
        "target": user.get("target", {})
    }
    
    pdf_buffer = create_pdf(user_name, plans_text, kbzhu_info)
    
    # Генерируем имя файла
    filename = generate_pdf_filename("рацион", duration, target_kcal)
    
    # Отправляем файл
    pdf_buffer.seek(0)  # Возвращаем указатель в начало
    pdf_file = BufferedInputFile(
        pdf_buffer.read(),
        filename=filename
    )
    
    await callback.message.answer_document(
        pdf_file,
        caption=f"🌿 Твой план питания на {duration} {'день' if duration == 1 else 'дня' if duration <= 4 else 'дней'}"
    )
    
    await callback.answer("✅ PDF готов!")


@router.callback_query(F.data == "export_shopping_list")
async def export_shopping_list(callback: CallbackQuery):
    """Экспорт списка покупок в PDF."""
    user_id = callback.from_user.id
    user = await storage.get_user(user_id)
    
    # Получаем последний план из истории
    history = await storage.get_plans_history(user_id)
    if not history:
        await callback.message.answer(
            "⚠️ Сначала создай план питания.",
            reply_markup=main_menu()
        )
        await callback.answer()
        return
    
    last_plan = history[-1]
    duration = last_plan["duration"]
    target_kcal = last_plan["kcal"]
    
    # Получаем последнюю комбинацию для экспорта списка покупок
    offered_combinations = await storage.get_offered_combinations(user_id)
    
    # Генерируем тот же план (игнорируем хэш)
    plans_text, _ = meal_plans.get_multi_day_plan(duration, target_kcal, offered_combinations)
    
    # Создаём PDF со списком покупок
    await callback.message.answer("🛒 Создаю список покупок...")
    
    user_name = callback.from_user.first_name or "Пользователь"
    
    pdf_buffer = create_shopping_list_pdf(user_name, plans_text)
    
    # Генерируем имя файла
    filename = generate_pdf_filename("список покупок", duration, target_kcal)
    
    # Отправляем файл
    pdf_buffer.seek(0)  # Возвращаем указатель в начало
    pdf_file = BufferedInputFile(
        pdf_buffer.read(),
        filename=filename
    )
    
    await callback.message.answer_document(
        pdf_file,
        caption=f"🛒 Список покупок на {duration} {'день' if duration == 1 else 'дня' if duration <= 4 else 'дней'}"
    )
    
    await callback.answer("✅ Список покупок готов!")


@router.callback_query(F.data == "regenerate_plan")
async def regenerate_plan(callback: CallbackQuery):
    """Перегенерировать план питания (новая комбинация)."""
    user_id = callback.from_user.id
    user = await storage.get_user(user_id)
    
    # Получаем последний план из истории
    history = await storage.get_plans_history(user_id)
    if not history:
        await callback.message.answer(
            "⚠️ Сначала создай план питания.",
            reply_markup=main_menu()
        )
        await callback.answer()
        return
    
    last_plan = history[-1]
    duration = last_plan["duration"]
    target_kcal = last_plan["kcal"]
    
    # Уведомляем пользователя
    await callback.message.answer(
        f"🔄 Готовлю новый вариант плана на {duration} {'день' if duration == 1 else 'дня' if duration <= 4 else 'дней'}..."
    )
    
    # УДАЛЯЕМ предыдущий план из истории - пользователь его отклонил
    await storage.remove_last_offered_combination(user_id)
    await storage.remove_last_plan_from_history(user_id)
    
    # Получаем обновленную историю предложенных комбинаций
    offered_combinations = await storage.get_offered_combinations(user_id)
    
    # Генерируем НОВЫЙ уникальный план
    plans_text, combination_hash = meal_plans.get_multi_day_plan(duration, target_kcal, offered_combinations)
    
    # Сохраняем хэш НОВОГО плана
    await storage.add_offered_combination(user_id, combination_hash)
    
    # Сохраняем в историю
    await storage.add_plan_to_history(user_id, {
        "duration": duration,
        "kcal": target_kcal,
        "goal": last_plan.get("goal", "")
    })
    
    # Отправляем новые планы
    for i, plan_text in enumerate(plans_text, 1):
        if len(plan_text) > 4000:
            chunks = [plan_text[i:i+4000] for i in range(0, len(plan_text), 4000)]
            for chunk in chunks:
                await callback.message.answer(chunk, parse_mode="Markdown")
        else:
            await callback.message.answer(plan_text, parse_mode="Markdown")
    
    # Предлагаем экспорт
    await callback.message.answer(
        "✅ Новый план готов!\n\n"
        "Хочешь сохранить его в PDF и получить список покупок для него?",
        reply_markup=export_pdf_keyboard()
    )
    
    # Логируем
    username = callback.from_user.username or callback.from_user.first_name or "пользователь"
    await log_bot_response(
        callback.bot, user_id, username,
        f"План питания перегенерирован на {duration} дней ({target_kcal} ккал)"
    )
    
    await callback.answer("✅ План обновлён!")


@router.callback_query(F.data == "save_favorite")
async def save_favorite(callback: CallbackQuery):
    """Сохранить рацион в любимые."""
    user_id = callback.from_user.id
    user = await storage.get_user(user_id)
    
    # Получаем последний план из истории
    history = await storage.get_plans_history(user_id)
    if not history:
        await callback.message.answer(
            "⚠️ Сначала создай план питания.",
            reply_markup=main_menu()
        )
        await callback.answer()
        return
    
    last_plan = history[-1]
    duration = last_plan["duration"]
    target_kcal = last_plan["kcal"]
    
    # Получаем последнюю комбинацию для восстановления плана
    offered_combinations = await storage.get_offered_combinations(user_id)
    
    # Генерируем тот же план (игнорируем хэш)
    plans_text, _ = meal_plans.get_multi_day_plan(duration, target_kcal, offered_combinations)
    
    # Сохраняем в любимые
    await storage.add_favorite_plan(user_id, {
        "duration": duration,
        "kcal": target_kcal,
        "goal": last_plan.get("goal", ""),
        "plans_text": plans_text,  # Сохраняем текст рациона
        "name": f"Рацион на {duration} {'день' if duration == 1 else 'дня' if duration <= 4 else 'дней'} ({target_kcal} ккал)"
    })
    
    await callback.message.answer(
        "💚 Рацион сохранен в любимые!\n\n"
        "Вы можешь найти его в 🪴 Личный кабинет → 💚 Любимые рационы",
        reply_markup=main_menu()
    )
    
    await callback.answer("✅ Сохранено!")
