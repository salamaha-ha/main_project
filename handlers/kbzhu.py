"""Хендлеры для расчёта КБЖУ."""
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message, CallbackQuery
from html import escape

from database import storage
from services import calculate_full_kbzhu
from keyboards import choose_target, main_menu
from utils import log_user_message, log_bot_response
from config import ADMIN_CHAT_ID
from services.kbzhu import calculate_macros

router = Router()


class KbzhuStates(StatesGroup):
    """Состояния для расчёта КБЖУ."""
    height = State()
    weight = State()
    age = State()
    sex = State()
    activity = State()


@router.message(F.text == "🌿 КБЖУ")
async def kbzhu_start(message: Message, state: FSMContext):
    """Начало расчёта КБЖУ."""
    await state.set_state(KbzhuStates.height)
    
    await message.answer(
        "🌿 Давай рассчитаем твою норму калорий и нутриентов.\n\n"
        "📏 Введите свой рост в см (например, 168):",
        reply_markup=main_menu()
    )


@router.message(KbzhuStates.height, F.text.regexp(r"^\d{2,3}$"))
async def kbzhu_height(message: Message, state: FSMContext):
    """Обработка роста."""
    await state.update_data(height=int(message.text))
    await state.set_state(KbzhuStates.weight)
    
    await message.answer("⚖️ Введи свой вес в кг (например, 63):")


@router.message(KbzhuStates.weight, F.text.regexp(r"^\d{2,3}$"))
async def kbzhu_weight(message: Message, state: FSMContext):
    """Обработка веса."""
    await state.update_data(weight=int(message.text))
    await state.set_state(KbzhuStates.age)
    
    await message.answer("🎂 Введи свой возраст (полных лет, например, 28):")


@router.message(KbzhuStates.age, F.text.regexp(r"^\d{1,2}$"))
async def kbzhu_age(message: Message, state: FSMContext):
    """Обработка возраста."""
    await state.update_data(age=int(message.text))
    await state.set_state(KbzhuStates.sex)
    
    await message.answer("👤 Укажи свой пол (М/Ж):")


@router.message(KbzhuStates.sex, F.text.regexp(r"^[МмЖж]$"))
async def kbzhu_sex(message: Message, state: FSMContext):
    """Обработка пола."""
    await state.update_data(sex=message.text.upper())
    await state.set_state(KbzhuStates.activity)
    
    activity_text = (
        "🏃 Укажи уровень физической активности (число от 0 до 4):\n\n"
        "0️⃣ — Сидячий образ жизни\n"
        "1️⃣ — Лёгкая активность (1-3 раза/неделю)\n"
        "2️⃣ — Умеренная активность (3-5 раз/неделю)\n"
        "3️⃣ — Высокая активность (6-7 раз/неделю)\n"
        "4️⃣ — Очень высокая активность (физический труд)"
    )
    
    await message.answer(activity_text)


@router.message(KbzhuStates.activity, F.text.regexp(r"^[0-4]$"))
async def kbzhu_done(message: Message, state: FSMContext):
    """Финальный расчёт КБЖУ."""
    data = await state.get_data()
    user_id = message.from_user.id
    activity_level = int(message.text)
    
    # Рассчитываем КБЖУ
    kbzhu = calculate_full_kbzhu(
        height_cm=data["height"],
        weight_kg=data["weight"],
        age=data["age"],
        sex=data["sex"],
        activity_level=activity_level
    )
    surplus_kcal = round(kbzhu["tdee"] * 1.15)
    surplus_pfc = calculate_macros(surplus_kcal)
    kbzhu["surplus15"] = surplus_kcal
    kbzhu["surplus15_pfc"] = surplus_pfc
    
    # Рассчитываем и сохраняем ИМТ + анкету
    height_m = data["height"] / 100
    bmi = round(data["weight"] / (height_m ** 2), 1)
    await storage.update_user(
        user_id,
        {
            "height": data["height"],
            "weight": data["weight"],
            "age": data["age"],
            "sex": data["sex"],
            "activity": activity_level,
            "bmi": bmi,
        }
    )
    
    # Сохраняем в БД
    await storage.set_kbzhu(user_id, kbzhu)
    
    # Формируем ответ
    p_m, f_m, c_m = kbzhu["tdee_pfc"]
    p_d, f_d, c_d = kbzhu["def15_pfc"]
    
    p_s, f_s, c_s = kbzhu["surplus15_pfc"]
    
    response_text = (
        f"✨ **Твои показатели готовы!**\n\n"
        f"💚 **Базовый метаболизм:** {kbzhu['bmr']} ккал/день\n\n"
        f"🌿 **Поддержание веса:** {kbzhu['tdee']} ккал\n"
        f"   • Белки: {p_m} г • Жиры: {f_m} г • Углеводы: {c_m} г\n\n"
        f"🍃 **Дефицит ~15%:** {kbzhu['def15']} ккал\n"
        f"   • Белки: {p_d} г • Жиры: {f_d} г • Углеводы: {c_d} г\n\n"
        f"🌱 **Набор массы (+15%):** {kbzhu['surplus15']} ккал\n"
        f"   • Белки: {p_s} г • Жиры: {f_s} г • Углеводы: {c_s} г\n\n"
        f"Выбери свою цель:"
    )
    
    await message.answer(
        response_text,
        reply_markup=choose_target(),
        parse_mode="Markdown"
    )
    
    # Логируем
    username = message.from_user.username or message.from_user.first_name or "пользователь"
    await log_bot_response(message.bot, user_id, username, f"КБЖУ рассчитано: {kbzhu}")
    
    await state.clear()


@router.callback_query(F.data.startswith("target:"))
async def set_target(callback: CallbackQuery):
    """Установка целевой калорийности."""
    user_id = callback.from_user.id
    target_type = callback.data.split(":")[1]  # maint или def15
    
    # Получаем КБЖУ пользователя
    user = await storage.get_user(user_id)
    kbzhu = user.get("kbzhu")
    
    if not kbzhu:
        await callback.message.answer(
            "⚠️ Сначала рассчитай КБЖУ.",
            reply_markup=main_menu()
        )
        await callback.answer()
        return
    
    # Определяем целевые показатели
    if target_type == "maint":
        kcal = kbzhu["tdee"]
        pfc = kbzhu["tdee_pfc"]
        goal_name = "Поддержание веса"
    elif target_type == "def15":
        kcal = kbzhu["def15"]
        pfc = kbzhu["def15_pfc"]
        goal_name = "Дефицит"
    elif target_type == "surplus15":
        kcal = kbzhu["surplus15"]
        pfc = kbzhu["surplus15_pfc"]
        goal_name = "Набор массы"
    else:
        kcal = kbzhu["tdee"]
        pfc = kbzhu["tdee_pfc"]
        goal_name = "Поддержание веса"
    
    # Сохраняем цель
    await storage.set_target(user_id, {
        "type": target_type,
        "kcal": kcal,
        "pfc": pfc,
        "goal_name": goal_name
    })
    
    # Проверяем ИМТ для предупреждения
    low_bmi_warning = False
    bmi_value = None
    user_bmi = user.get("bmi")
    if user_bmi is not None:
        try:
            bmi_value = float(user_bmi)
        except (TypeError, ValueError):
            bmi_value = None
    
    if target_type == "def15" and bmi_value is not None and bmi_value < 18.5:
        low_bmi_warning = True
    
    response_blocks = [
        f"✨ Цель установлена: **{goal_name}**",
        f"💚 ~{kcal} ккал (Б {pfc[0]} г / Ж {pfc[1]} г / У {pfc[2]} г)"
    ]
    
    if low_bmi_warning and bmi_value is not None:
        response_blocks.append(
            "⚠️ **Внимание!**\n"
            "У тебя дефицит массы тела (ИМТ < 18.5). "
            "Дальнейшее снижение веса может быть опасно для здоровья.\n\n"
            "Я рекомендую проконсультироваться с нутрициологом Алёной. "
            "Твои данные отправлены для консультации."
        )
    
    response_blocks.append("Теперь можешь получить рацион! Нажми «🌱 Рационы».")
    
    await callback.message.answer(
        "\n\n".join(response_blocks),
        reply_markup=main_menu(),
        parse_mode="Markdown"
    )
    
    if low_bmi_warning and ADMIN_CHAT_ID:
        user_name = user.get("name") or callback.from_user.first_name or callback.from_user.username or "Пользователь"
        user_name_safe = escape(user_name)
        username = callback.from_user.username
        if username:
            user_link = f"@{username}"
        else:
            user_link = f'<a href="tg://user?id={user_id}">{user_name_safe}</a>'
        
        sex_value = str(user.get("sex", "")).strip().lower()
        if sex_value.startswith("м"):
            sex_display = "Мужской"
        elif sex_value.startswith("ж"):
            sex_display = "Женский"
        elif sex_value == "male":
            sex_display = "Мужской"
        elif sex_value == "female":
            sex_display = "Женский"
        else:
            sex_display = "Не указан"
        
        height_value = user.get("height", "—")
        weight_value = user.get("weight", "—")
        age_value = user.get("age", "—")
        
        def fmt_value(val, suffix=""):
            if val is None:
                return f"—{suffix}"
            try:
                if float(val).is_integer():
                    return f"{int(float(val))}{suffix}"
                return f"{float(val):.1f}{suffix}"
            except (TypeError, ValueError):
                return f"{val}{suffix}" if val != "" else f"—{suffix}"
        
        height_str = fmt_value(height_value, " см")
        weight_str = fmt_value(weight_value, " кг")
        age_str = fmt_value(age_value, " лет")
        
        admin_message = (
            f"⚠️ <b>ВНИМАНИЕ: Пользователь с дефицитом массы тела!</b>\n\n"
            f"👤 <b>Имя:</b> {user_name_safe}\n"
            f"💬 <b>Контакт:</b> {user_link}\n"
            f"🆔 <b>User ID:</b> {user_id}\n\n"
            f"📊 <b>ИМТ:</b> {bmi_value:.1f} (норма: 18.5-24.9)\n"
            f"📏 <b>Рост:</b> {height_str}\n"
            f"⚖️ <b>Вес:</b> {weight_str}\n"
            f"🎂 <b>Возраст:</b> {age_str}\n"
            f"👤 <b>Пол:</b> {sex_display}\n"
            f"🎯 <b>Выбранная цель:</b> Дефицит калорий (~15%)\n\n"
            f"❗️ Пользователь выбрал снижение веса при дефиците массы тела!"
        )
        
        try:
            await callback.bot.send_message(
                chat_id=int(ADMIN_CHAT_ID),
                text=admin_message,
                parse_mode="HTML"
            )
        except Exception as e:
            print(f"Ошибка отправки админу: {e}")
    
    await callback.answer()

