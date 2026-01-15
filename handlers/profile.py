"""Хендлеры личного кабинета и подписки."""
from datetime import datetime
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile, LabeledPrice, PreCheckoutQuery

from database import storage
from keyboards import main_menu, personal_cabinet_menu, subscription_keyboard
from utils import log_subscription_event
from config import PAYMENT_TOKEN

router = Router()


@router.message(F.text == "🪴 Личный кабинет")
async def personal_cabinet(message: Message):
    """Меню личного кабинета."""
    await message.answer(
        "🪴 Личный кабинет\n\nВыбери раздел:",
        reply_markup=personal_cabinet_menu()
    )


@router.message(F.text == "📋 Мои данные")
async def my_data(message: Message):
    """Мои данные - профиль пользователя."""
    user_id = message.from_user.id
    user = await storage.get_user(user_id)
    
    # Формируем информацию о профиле
    lines = ["🪴 твой профиль\n"]
    
    # Антропометрия и ИМТ
    height_cm = None
    weight_kg = None
    anthropometry = []
    
    height = user.get("height")
    if height is not None:
        try:
            height_cm = float(height)
            if height_cm > 0:
                height_display = str(int(height_cm)) if height_cm.is_integer() else f"{height_cm:.1f}"
                anthropometry.append(f"• Рост: {height_display} см")
        except (TypeError, ValueError):
            height_cm = None
    
    weight = user.get("weight")
    if weight is not None:
        try:
            weight_kg = float(weight)
            if weight_kg > 0:
                weight_display = str(int(weight_kg)) if weight_kg.is_integer() else f"{weight_kg:.1f}"
                anthropometry.append(f"• Вес: {weight_display} кг")
        except (TypeError, ValueError):
            weight_kg = None
    
    if anthropometry:
        lines.append("📐 Антропометрия:\n" + "\n".join(anthropometry) + "\n")
    
    bmi = None
    if height_cm and weight_kg:
        try:
            height_m = height_cm / 100
            if height_m > 0:
                bmi = weight_kg / (height_m ** 2)
        except (ZeroDivisionError, TypeError, ValueError):
            bmi = None
    
    if bmi is None:
        stored_bmi = user.get("bmi")
        if stored_bmi is not None:
            try:
                bmi = float(stored_bmi)
            except (TypeError, ValueError):
                bmi = None
    
    if bmi is not None:
        lines.append(f"📊 ИМТ (Индекс массы тела): {bmi:.1f}\n")
    
    # КБЖУ
    kbzhu = user.get("kbzhu")
    if kbzhu:
        lines.append(
            f"💚 Твои показатели:\n"
            f"• Базовый метаболизм: {kbzhu.get('bmr', '—')} ккал/день\n"
            f"• Поддержание: {kbzhu.get('tdee', '—')} ккал\n"
            f"• Дефицит: {kbzhu.get('def15', '—')} ккал\n"
        )
    
    # Цель
    target = user.get("target")
    if target:
        pfc = target.get("pfc", (0, 0, 0))
        lines.append(
            f"\n✨ Текущая цель: {target.get('goal_name', '—')}\n"
            f"• {target.get('kcal', '—')} ккал (Б {pfc[0]} г / Ж {pfc[1]} г / У {pfc[2]} г)\n"
        )
    
    # DEBQ
    debq = user.get("debq")
    if debq:
        high_types = debq.get('high_types', [])
        interpretation = debq.get('interpretation', '')
        
        if high_types and interpretation:
            # Переводим типы на русский с описаниями для краткого отображения
            types_map = {
                "restrained": ("Ограничительный", "контроль питания"),
                "emotional": ("Эмоциогенный", "еда от эмоций"),
                "external": ("Экстернальный", "реакция на внешние стимулы")
            }
            types_list = []
            for t in high_types:
                if t in types_map:
                    name, desc = types_map[t]
                    types_list.append(f"{name} ({desc})")
            types_str = ", ".join(types_list)
            
            # Добавляем типы и полную интерпретацию
            lines.append(f"\n🍃 Тест пищевого поведения:\n{types_str}\n")
            lines.append(f"\n{interpretation}\n")
        elif interpretation:
            # Если есть только интерпретация (без выраженных нарушений)
            lines.append(f"\n🍃 Тест пищевого поведения:\n{interpretation}\n")
        else:
            lines.append(f"\n🍃 Тест пищевого поведения: пройден\n")
    
    # Подписка
    is_subscribed = await storage.is_subscribed(user_id)
    if user.get("is_premium"):
        lines.append("\n✨ Подписка: Премиум (активна)")
    elif is_subscribed:
        trial_until = user.get("trial_until", "")
        try:
            trial_date = datetime.fromisoformat(trial_until)
            days_left = (trial_date - datetime.now()).days
            lines.append(f"\n🎁 Пробный период: {days_left} дн.")
        except:
            lines.append("\n🎁 Пробный период: активен")
    else:
        lines.append("\n💭 Подписка: не активна")
    
    if not kbzhu and not target and not debq:
        lines.append("\nПока данных нет. Пройдите расчёт КБЖУ или тест DEBQ.")
    
    await message.answer(
        "\n".join(lines),
        reply_markup=main_menu()
    )


@router.message(F.text == "💚 Любимые рационы")
async def favorite_plans(message: Message):
    """Показать любимые рационы."""
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    
    user_id = message.from_user.id
    favorites = await storage.get_favorite_plans(user_id)
    
    if not favorites:
        await message.answer(
            "💚 У тебя пока нет сохраненных рационов.\n\n"
            "Сохраните понравившийся рацион, нажав кнопку "
            "\"💚 Сохранить в любимые\" после генерации плана!",
            reply_markup=main_menu()
        )
        return
    
    # Показываем список любимых рационов
    text = f"💚 Твои любимые рационы ({len(favorites)}):\n\n"
    
    keyboard = []
    for fav in favorites:
        saved_date = datetime.fromisoformat(fav['saved_at']).strftime('%d.%m.%y')
        name = fav.get('name', f"Рацион {fav['id']}")
        
        # Кнопки: Показать | Удалить
        keyboard.append([
            InlineKeyboardButton(
                text=f"📖 {name} (сохранен {saved_date})",
                callback_data=f"show_fav:{fav['id']}"
            )
        ])
        keyboard.append([
            InlineKeyboardButton(
                text="❌ Убрать из любимых",
                callback_data=f"remove_fav:{fav['id']}"
            )
        ])
    
    await message.answer(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )


@router.callback_query(F.data.startswith("show_fav:"))
async def show_favorite_plan(callback: CallbackQuery):
    """Показать любимый рацион."""
    from keyboards import export_pdf_keyboard
    
    user_id = callback.from_user.id
    plan_id = int(callback.data.split(":")[1])
    
    favorites = await storage.get_favorite_plans(user_id)
    favorite = next((f for f in favorites if f['id'] == plan_id), None)
    
    if not favorite:
        await callback.message.answer(
            "⚠️ Рацион не найден.",
            reply_markup=main_menu()
        )
        await callback.answer()
        return
    
    # Отправляем рацион текстом
    plans_text = favorite.get('plans_text', [])
    
    for i, plan_text in enumerate(plans_text, 1):
        if len(plan_text) > 4000:
            chunks = [plan_text[i:i+4000] for i in range(0, len(plan_text), 4000)]
            for chunk in chunks:
                await callback.message.answer(chunk, parse_mode="Markdown")
        else:
            await callback.message.answer(plan_text, parse_mode="Markdown")
    
    # НЕ предлагаем снова сохранить в любимые (он уже там)
    # Но можно экспортировать в PDF
    await callback.message.answer(
        "✅ Вот ваш любимый рацион!\n\n"
        "Хотите скачать его в PDF?",
        reply_markup=export_pdf_keyboard()
    )
    
    await callback.answer()


@router.callback_query(F.data.startswith("remove_fav:"))
async def remove_favorite_plan(callback: CallbackQuery):
    """Удалить рацион из любимых."""
    user_id = callback.from_user.id
    plan_id = int(callback.data.split(":")[1])
    
    await storage.remove_favorite_plan(user_id, plan_id)
    
    await callback.message.edit_text(
        "❌ Рацион удален из любимых."
    )
    
    await callback.answer("✅ Удалено!")


@router.message(F.text == "✨ Подписка")
async def subscription_info_button(message: Message):
    """Информация о подписке из личного кабинета."""
    user_id = message.from_user.id
    user = await storage.get_user(user_id)
    
    is_subscribed = await storage.is_subscribed(user_id)
    
    if user.get("is_premium"):
        text = (
            "✨ **У тебя активна премиум-подписка!**\n\n"
            "Вы можешь пользоваться всеми функциями бота без ограничений."
        )
    elif is_subscribed:
        trial_until = user.get("trial_until", "")
        try:
            trial_date = datetime.fromisoformat(trial_until)
            days_left = (trial_date - datetime.now()).days
            text = (
                f"🎁 **Пробный период активен!**\n\n"
                f"Осталось дней: **{days_left}**\n\n"
                f"После окончания пробного периода для доступа к планам питания "
                f"потребуется оформить подписку."
            )
        except:
            text = "🎁 **Пробный период активен!**"
    else:
        text = (
            "✨ **Подписка**\n\n"
            "🎁 Первые 5 дней — в подарок\n"
            "💚 Далее — премиум-доступ\n\n"
            "С подпиской вы получаете:\n"
            "🌿 Безлимитные планы питания\n"
            "📄 Экспорт в красивом PDF\n"
            "💭 Персональные рекомендации\n"
            "💚 Поддержку нутрициолога"
        )
    
    await message.answer(
        text,
        reply_markup=subscription_keyboard(),
        parse_mode="Markdown"
    )


@router.callback_query(F.data == "subscribe")
async def subscribe_handler(callback: CallbackQuery):
    """Оформление подписки через ЮКассу."""
    import logging
    from config import SUBSCRIPTION_PRICE
    
    logger = logging.getLogger(__name__)
    user_id = callback.from_user.id
    
    logger.info(f"Обработка подписки для пользователя {user_id}, callback_data: {callback.data}")
    
    # Проверяем наличие токена оплаты
    if not PAYMENT_TOKEN or PAYMENT_TOKEN == "your_payment_token_here" or len(PAYMENT_TOKEN) < 10:
        logger.error(f"PAYMENT_TOKEN не установлен или неверный! Токен: {PAYMENT_TOKEN[:10] if PAYMENT_TOKEN else 'None'}...")
        await callback.answer(
            "⚠️ Платежная система не настроена.\n\n"
            "Для настройки оплаты:\n"
            "1. Откройте @BotFather в Telegram\n"
            "2. Выберите вашего бота\n"
            "3. Нажмите 'Payments' → 'Payment Provider'\n"
            "4. Выберите 'YooKassa' и настройте\n"
            "5. Добавьте токен в .env файл как PAYMENT_TOKEN",
            show_alert=True
        )
        return
    
    # Сразу отвечаем на callback, чтобы пользователь видел реакцию
    await callback.answer("⏳ Обрабатываю запрос...")
    
    try:
        logger.info(f"Отправка инвойса пользователю {user_id}, сумма: {SUBSCRIPTION_PRICE} копеек")
        # Отправляем инвойс на оплату
        await callback.bot.send_invoice(
            chat_id=user_id,
            title="💎 Премиум подписка",
            description=(
                "Безлимитный доступ к:\n"
                "🌿 Персональным рационам питания\n"
                "📄 Экспорту в PDF\n"
                "💚 Рекомендациям нутрициолога\n"
                "✨ Приоритетной поддержке"
            ),
            payload="premium_subscription",
            provider_token=PAYMENT_TOKEN,
            currency="RUB",
            prices=[
                LabeledPrice(label="Премиум подписка (месяц)", amount=SUBSCRIPTION_PRICE)  # 500 руб (в копейках)
            ],
            start_parameter="premium_subscription"
        )
        logger.info(f"Инвойс успешно отправлен пользователю {user_id}")
    except Exception as e:
        logger.error(f"Ошибка при отправке инвойса пользователю {user_id}: {e}", exc_info=True)
        error_str = str(e)
        
        # Более понятные сообщения об ошибках
        if "PAYMENT_PROVIDER_INVALID" in error_str:
            error_msg = (
                "⚠️ Платежный провайдер не настроен.\n\n"
                "Токен PAYMENT_TOKEN неверный или не настроен.\n"
                "Настройте платежи через @BotFather:\n"
                "1. Откройте @BotFather\n"
                "2. Выберите вашего бота\n"
                "3. Payments → Payment Provider → YooKassa\n"
                "4. Добавьте токен в .env"
            )
        elif "Bad Request" in error_str:
            error_msg = f"⚠️ Ошибка запроса: {error_str[:80]}"
        else:
            error_msg = f"⚠️ Ошибка: {error_str[:100]}"
        
        await callback.answer(
            error_msg,
            show_alert=True
        )


@router.callback_query(F.data == "sub_info")
async def subscription_details(callback: CallbackQuery):
    """Подробная информация о подписке."""
    text = (
        "ℹ️ **Подробнее о подписке**\n\n"
        "🎁 **Пробный период (5 дней):**\n"
        "• Полный доступ ко всем функциям\n"
        "• Расчёт КБЖУ\n"
        "• Тест DEBQ\n"
        "• Планы питания на 1/3/7 дней\n"
        "• Экспорт в PDF\n\n"
        "💎 **Премиум-подписка (500 ₽/месяц):**\n"
        "• Всё то же + безлимитно\n"
        "• Приоритетная поддержка\n"
        "• Новые функции первыми\n\n"
        "💳 Оплата через ЮКассу"
    )
    
    await callback.message.answer(
        text,
        reply_markup=subscription_keyboard(),
        parse_mode="Markdown"
    )
    
    await callback.answer()


@router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery):
    """Подтверждение заказа перед оплатой."""
    await pre_checkout_query.answer(ok=True)


@router.message(F.successful_payment)
async def successful_payment_handler(message: Message):
    """Обработка успешной оплаты."""
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name or "пользователь"
    
    # Активируем премиум
    await storage.activate_premium(user_id)
    
    # Логируем
    payment_info = message.successful_payment
    await log_subscription_event(
        message.bot, user_id, username,
        f"Подписка оплачена: {payment_info.total_amount / 100} {payment_info.currency}"
    )
    
    await message.answer(
        "✅ **Оплата прошла успешно!**\n\n"
        "💎 Премиум-подписка активирована!\n\n"
        "Теперь у тебя безлимитный доступ ко всем функциям бота.\n"
        "Спасибо за поддержку! 💚",
        reply_markup=main_menu(),
        parse_mode="Markdown"
    )

