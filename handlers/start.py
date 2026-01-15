"""Стартовые хендлеры."""
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, FSInputFile
from html import escape

from database import storage
from keyboards import main_menu
from utils import log_user_message
from services.prompts import GREETING_TEXT_FIRST, GREETING_TEXT_RETURN
from services import calculate_full_kbzhu
from config import ADMIN_CHAT_ID
from pathlib import Path

router = Router()


class FirstVisitStates(StatesGroup):
    """Состояния для первого посещения."""
    confirm_name = State()
    sex = State()
    age = State()
    height = State()
    weight = State()
    activity = State()
    goal = State()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Обработка команды /start."""
    await state.clear()
    
    user_id = message.from_user.id
    user = await storage.get_user(user_id)
    user_name = message.from_user.first_name or message.from_user.username or "пользователь"
    
    # Сохраняем имя и username пользователя (если еще не сохранено)
    if not user.get("name") or not user.get("username"):
        await storage.update_user(user_id, {
            "name": message.from_user.first_name or "",
            "username": message.from_user.username or ""
        })
    
    # Определяем первый ли это заход (проверяем наличие КБЖУ или планов)
    is_first_visit = not user.get("kbzhu") and not user.get("plans_history")
    
    # Если первый заход - запускаем форму сбора данных
    if is_first_visit:
        greeting = GREETING_TEXT_FIRST.format(name=user_name)
        await message.answer(greeting)
        
        # Отправляем визитку Алёны
        card_path = Path("data/Alena Dmitrieva.pdf")
        if card_path.exists():
            try:
                card_file = FSInputFile(card_path)
                await message.answer_document(
                    card_file,
                    caption="📇 Визитка нутрициолога Алёны Дмитриевой"
                )
            except Exception as e:
                print(f"Ошибка отправки визитки: {e}")
        
        # Сохраняем имя из Telegram для подтверждения
        await state.update_data(suggested_name=user_name)
        await state.set_state(FirstVisitStates.confirm_name)
        
        name_keyboard = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="✅ Да")]],
            resize_keyboard=True,
            one_time_keyboard=True
        )
        
        await message.answer(
            f"🌿 Тебя зовут {user_name}, верно?\n\n"
            "Нажми ✅ Да или напиши свое имя:",
            reply_markup=name_keyboard
        )
    else:
        # Повторный заход
        greeting = GREETING_TEXT_RETURN.format(name=user_name)
        await message.answer(
            greeting,
            reply_markup=main_menu()
        )


@router.message(FirstVisitStates.confirm_name)
async def confirm_name(message: Message, state: FSMContext):
    """Подтверждение или ввод своего имени."""
    text = message.text.strip()
    
    if text == "✅ Да":
        # Берем предложенное имя из Telegram
        data = await state.get_data()
        name = data["suggested_name"]
    else:
        # Используем введенное имя
        if len(text) > 0 and len(text) <= 50:
            name = text
        else:
            await message.answer("❌ Имя должно быть от 1 до 50 символов. Попробуйте еще раз:")
            return
    
    await state.update_data(name=name)
    
    # Переходим к полу
    await state.set_state(FirstVisitStates.sex)
    sex_keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Мужской"), KeyboardButton(text="Женский")]],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    await message.answer(
        "🌿 Укажите ваш пол:",
        reply_markup=sex_keyboard
    )


@router.message(FirstVisitStates.sex)
async def first_visit_sex(message: Message, state: FSMContext):
    """Сбор пола при первом входе."""
    text = message.text.strip().upper()
    
    # Принимаем: "Мужской", "Женский", "М", "Ж"
    if text in ["МУЖСКОЙ", "М"]:
        sex_letter = "М"
    elif text in ["ЖЕНСКИЙ", "Ж"]:
        sex_letter = "Ж"
    else:
        await message.answer("❌ Пожалуйста, выбери пол: Мужской или Женский (или напиши М/Ж)")
        return
    
    await state.update_data(sex=sex_letter)
    await state.set_state(FirstVisitStates.age)
    
    await message.answer(
        "🎂 Сколько вам полных лет?",
        reply_markup=main_menu()
    )


@router.message(FirstVisitStates.age, F.text.regexp(r"^\d{1,2}$"))
async def first_visit_age(message: Message, state: FSMContext):
    """Сбор возраста при первом входе."""
    await state.update_data(age=int(message.text))
    await state.set_state(FirstVisitStates.height)
    
    await message.answer("📏 Какой у тебя рост (в см)?")


@router.message(FirstVisitStates.height, F.text.regexp(r"^\d{2,3}$"))
async def first_visit_height(message: Message, state: FSMContext):
    """Сбор роста при первом входе."""
    await state.update_data(height=int(message.text))
    await state.set_state(FirstVisitStates.weight)
    
    await message.answer("⚖️ Какой у тебя вес (в кг)?")


@router.message(FirstVisitStates.weight, F.text.regexp(r"^\d{2,3}$"))
async def first_visit_weight(message: Message, state: FSMContext):
    """Сбор веса при первом входе."""
    await state.update_data(weight=int(message.text))
    await state.set_state(FirstVisitStates.activity)
    
    activity_text = (
        "🏃 Укажите уровень физической активности (число от 0 до 4):\n\n"
        "0️⃣ — Сидячий образ жизни\n"
        "1️⃣ — Лёгкая активность (1-3 раза/неделю)\n"
        "2️⃣ — Умеренная активность (3-5 раз/неделю)\n"
        "3️⃣ — Высокая активность (6-7 раз/неделю)\n"
        "4️⃣ — Очень высокая активность (физический труд)"
    )
    
    await message.answer(activity_text)


@router.message(FirstVisitStates.activity, F.text.regexp(r"^[0-4]$"))
async def first_visit_activity(message: Message, state: FSMContext):
    """Сбор активности при первом входе."""
    await state.update_data(activity=int(message.text))
    await state.set_state(FirstVisitStates.goal)
    
    goal_keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Поддержание")],
            [KeyboardButton(text="Дефицит"), KeyboardButton(text="Набор")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    
    await message.answer(
        "🎯 Какая у тебя цель?",
        reply_markup=goal_keyboard
    )


@router.message(FirstVisitStates.goal, F.text.in_(["Поддержание", "Дефицит", "Набор"]))
async def first_visit_done(message: Message, state: FSMContext):
    """Завершение формы и расчет КБЖУ + ИМТ."""
    data = await state.get_data()
    user_id = message.from_user.id
    
    # Определяем тип цели
    if message.text == "Дефицит":
        goal_type = "def15"
    elif message.text == "Набор":
        goal_type = "surplus15"
    else:
        goal_type = "maint"
    
    goal_name = message.text
    
    # Рассчитываем КБЖУ
    kbzhu = calculate_full_kbzhu(
        height_cm=data["height"],
        weight_kg=data["weight"],
        age=data["age"],
        sex=data["sex"],
        activity_level=data["activity"]
    )
    
    # Рассчитываем ИМТ (BMI) = вес(кг) / (рост в метрах)²
    height_m = data["height"] / 100
    bmi = round(data["weight"] / (height_m ** 2), 1)
    
    # Добавляем профицит +15% (для набора массы)
    from services.kbzhu import calculate_macros
    surplus_kcal = round(kbzhu["tdee"] * 1.15)
    surplus_pfc = calculate_macros(surplus_kcal)
    kbzhu["surplus15"] = surplus_kcal
    kbzhu["surplus15_pfc"] = surplus_pfc
    
    # Сохраняем анкетные данные и ИМТ
    await storage.update_user(
        user_id,
        {
            "height": data["height"],
            "weight": data["weight"],
            "age": data["age"],
            "sex": data["sex"],
            "activity": data["activity"],
            "bmi": bmi,
        }
    )
    
    # Сохраняем КБЖУ
    await storage.set_kbzhu(user_id, kbzhu)
    
    # Определяем целевые показатели
    if goal_type == "maint":
        kcal = kbzhu["tdee"]
        pfc = kbzhu["tdee_pfc"]
    elif goal_type == "def15":
        kcal = kbzhu["def15"]
        pfc = kbzhu["def15_pfc"]
    else:  # surplus15
        kcal = kbzhu["surplus15"]
        pfc = kbzhu["surplus15_pfc"]
    
    # Сохраняем цель
    await storage.set_target(user_id, {
        "type": goal_type,
        "kcal": kcal,
        "pfc": pfc,
        "goal_name": goal_name
    })
    
    # Формируем ответ
    p_m, f_m, c_m = kbzhu["tdee_pfc"]
    p_d, f_d, c_d = kbzhu["def15_pfc"]
    p_s, f_s, c_s = kbzhu["surplus15_pfc"]
    
    response_text = (
        f"✨ **Отлично, {data['name']}! Твои показатели готовы:**\n\n"
        f"📊 **ИМТ (Индекс массы тела):** {bmi}\n\n"
        f"💚 **Базовый метаболизм:** {kbzhu['bmr']} ккал/день\n\n"
        f"🌿 **Поддержание веса:** {kbzhu['tdee']} ккал\n"
        f"   • Белки: {p_m} г • Жиры: {f_m} г • Углеводы: {c_m} г\n\n"
        f"🍃 **Дефицит ~15%:** {kbzhu['def15']} ккал\n"
        f"   • Белки: {p_d} г • Жиры: {f_d} г • Углеводы: {c_d} г\n\n"
        f"🌱 **Набор массы (+15%):** {kbzhu['surplus15']} ккал\n"
        f"   • Белки: {p_s} г • Жиры: {f_s} г • Углеводы: {c_s} г\n\n"
        f"✅ **Твоя цель:** {goal_name}\n"
        f"🎯 **Рекомендуемая калорийность:** ~{kcal} ккал (Б {pfc[0]} г / Ж {pfc[1]} г / У {pfc[2]} г)"
    )
    
    # Проверка ИМТ < 18.5 и цель = дефицит
    if bmi < 18.5 and goal_type == "def15":
        response_text += (
            "\n\n⚠️ **Внимание!**\n"
            "У тебя дефицит массы тела (ИМТ < 18.5). "
            "Дальнейшее снижение веса может быть опасно для здоровья.\n\n"
            "Я рекомендую проконсультироваться с нутрициологом Алёной. "
            "Твои данные отправлены для консультации."
        )
        
        # Отправляем данные админу
        if ADMIN_CHAT_ID:
            # Формируем ссылку на пользователя
            username = message.from_user.username
            user_name_safe = escape(data.get('name', 'Пользователь'))
            
            if username:
                user_link = f"@{username}"
            else:
                user_link = f'<a href="tg://user?id={user_id}">{user_name_safe}</a>'
            
            sex_value = str(data.get('sex', '')).strip().lower()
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
            
            admin_message = (
                f"⚠️ <b>ВНИМАНИЕ: Пользователь с дефицитом массы тела!</b>\n\n"
                f"👤 <b>Имя:</b> {user_name_safe}\n"
                f"💬 <b>Контакт:</b> {user_link}\n"
                f"🆔 <b>User ID:</b> {user_id}\n\n"
                f"📊 <b>ИМТ:</b> {bmi:.1f} (норма: 18.5-24.9)\n"
                f"📏 <b>Рост:</b> {data['height']} см\n"
                f"⚖️ <b>Вес:</b> {data['weight']} кг\n"
                f"🎂 <b>Возраст:</b> {data['age']} лет\n"
                f"👤 <b>Пол:</b> {sex_display}\n"
                f"🎯 <b>Выбранная цель:</b> Дефицит калорий (~15%)\n\n"
                f"❗️ Пользователь выбрал снижение веса при дефиците массы тела!"
            )
            
            try:
                await message.bot.send_message(
                    chat_id=int(ADMIN_CHAT_ID),
                    text=admin_message,
                    parse_mode="HTML"
                )
            except Exception as e:
                # Логируем ошибку, но не прерываем процесс
                print(f"Ошибка отправки админу: {e}")
    
    await message.answer(
        response_text,
        parse_mode="Markdown"
    )
    
    # Предлагаем дальнейшие действия
    await message.answer(
        "Давай продолжим: я уже могу сформировать для тебя здоровый рацион или можем пройти тест пищевого поведения",
        reply_markup=main_menu()
    )
    
    await state.clear()


@router.message(F.text == "🏡 Главное меню")
async def cmd_menu(message: Message, state: FSMContext):
    """Возврат в главное меню."""
    await state.clear()
    
    user_name = message.from_user.first_name or message.from_user.username or "пользователь"
    
    await message.answer(
        f"🌿 Главное меню:\nЧем могу помочь, {user_name}?",
        reply_markup=main_menu()
    )


@router.message(F.text == "👩‍⚕️ О нутрициологе")
async def about_nutritionist(message: Message):
    """Информация о нутрициологе Алёне Дмитриевой."""
    text = (
        "👩‍⚕️ **О твоем нутрициологе**\n\n"
        "Привет! Я — **Алёна Дмитриева**, твой персональный нутрициолог.\n\n"
        
        "📚 **Образование и квалификация:**\n"
        "• Дипломированный консультант по коррекции веса и пищевого поведения\n"
        "• Нутрициолог с дипломом Московского Института психоанализа\n"
        "• Сертификаты множества образовательных программ в сфере питания и спорта\n\n"
        
        "🎯 **Основное направление моей работы:**\n"
        "Работа с нарушениями пищевого поведения через коррекцию паттернов мышления, поведения и "
        "полную модификацию образа жизни, включая сон, ежедневную активность и тренировки.\n\n"
        
        "💎 **Главная цель и ценность:**\n"
        "Стабильный и долгосрочный результат **без диет**, интенсивных тренировок и других ограничений.\n\n"
        
        "🌿 **Мой подход:**\n"
        "• Обучение выбору продуктов и составлению здорового рациона\n"
        "• Учет индивидуальных предпочтений и особенностей каждого человека\n"
        "• Все рекомендации основаны на доказательной медицине и научных исследованиях\n\n"
        
        "🏥 **Философия здоровья:**\n"
        "Здоровье — это состояние полного физического, душевного и социального благополучия, "
        "а не только отсутствие болезней. Вес является основной метрикой в оценке здоровья в любом возрасте. "
        "Персонализированный подход в решении вопросов питания и образа жизни крайне важен.\n\n"
        
        "❌ **Я НЕ:**\n"
        "• НЕ заставляю пить смузи\n"
        "• НЕ прошу отказаться от сахара, глютена и лактозы\n"
        "• НЕ назначаю БАДы и чекапы\n\n"
        
        "✨ **Вместо этого:**\n"
        "Совместно с тобой мы создадим уникальную устойчивую систему, которая будет вписываться "
        "под все контексты именно твоей жизни.\n\n"
        
        "💡 **Я уверена:**\n"
        "Ты знаешь ЧТО нужно делать! Мы вместе находим способы КАК это сделать комфортно.\n\n"
        
        "━━━━━━━━━━━━━━━━━\n\n"
        
        "📅 **Готов(а) начать свой путь к здоровью?**\n\n"
        
        "Запишись на персональную консультацию, нажав кнопку **«📅 Консультация»** в главном меню. "
        "Я помогу тебе разобраться в твоих индивидуальных потребностях и составлю план, который будет работать именно для тебя!\n\n"
        
        "💚 С заботой о твоем здоровье,\n"
        "Алёна Дмитриева"
    )
    
    await message.answer(text, parse_mode="Markdown", reply_markup=main_menu())
    
    # Отправляем визитку PDF
    from aiogram.types import FSInputFile
    from pathlib import Path
    
    card_path = Path("data/Alena Dmitrieva.pdf")
    if card_path.exists():
        card_file = FSInputFile(card_path)
        await message.answer_document(
            card_file,
            caption="📇 Визитка Алёны Дмитриевой"
        )

