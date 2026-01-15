"""Клавиатуры бота."""
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton


def main_menu() -> ReplyKeyboardMarkup:
    """Главное меню бота."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🌱 Рационы"), KeyboardButton(text="🧪 Тесты")],
            [KeyboardButton(text="🪴 Личный кабинет"), KeyboardButton(text="❓ Задать вопрос")],
            [KeyboardButton(text="📅 Консультация"), KeyboardButton(text="👩‍⚕️ О нутрициологе")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Что вас интересует?"
    )


def personal_cabinet_menu() -> ReplyKeyboardMarkup:
    """Меню личного кабинета."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📋 Мои данные"), KeyboardButton(text="💚 Любимые рационы")],
            [KeyboardButton(text="✨ Подписка"), KeyboardButton(text="🏡 Главное меню")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Личный кабинет"
    )


def tests_menu() -> ReplyKeyboardMarkup:
    """Меню тестов."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🌿 КБЖУ"), KeyboardButton(text="🍃 Пищевое поведение")],
            [KeyboardButton(text="🏡 Главное меню")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите тест"
    )


def choose_target() -> InlineKeyboardMarkup:
    """Выбор целевой калорийности."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Поддержание", callback_data="target:maint"),
                InlineKeyboardButton(text="Дефицит", callback_data="target:def15"),
                InlineKeyboardButton(text="Набор", callback_data="target:surplus15"),
            ]
        ]
    )


def choose_plan_duration() -> InlineKeyboardMarkup:
    """Выбор длительности плана питания."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="1 день", callback_data="plan:1"),
                InlineKeyboardButton(text="3 дня", callback_data="plan:3"),
                InlineKeyboardButton(text="7 дней", callback_data="plan:7"),
            ]
        ]
    )


def export_pdf_keyboard() -> InlineKeyboardMarkup:
    """Кнопки экспорта в PDF, списка покупок, перегенерации и сохранения в избранное."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🌿 Скачать рацион (PDF)", callback_data="export_pdf")],
            [InlineKeyboardButton(text="🛒 Список покупок (PDF)", callback_data="export_shopping_list")],
            [InlineKeyboardButton(text="💚 Сохранить в любимые", callback_data="save_favorite")],
            [InlineKeyboardButton(text="🔄 Изменить рацион", callback_data="regenerate_plan")]
        ]
    )


def subscription_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура подписки."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✨ Оформить подписку", callback_data="subscribe")],
            [InlineKeyboardButton(text="💚 Подробнее", callback_data="sub_info")],
        ]
    )

