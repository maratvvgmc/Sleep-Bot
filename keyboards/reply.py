from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

BTN_DREAM = "🌙 Мой сон"
BTN_CHALLENGE = "🎯 Вызов дня"
BTN_STATS = "📊 Статистика"
BTN_WAKE_TIME = "⏰ Время пробуждения"
BTN_MOON = "🌘 Лунный день"
BTN_HELP = "ℹ️ Помощь"


def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_DREAM), KeyboardButton(text=BTN_CHALLENGE)],
            [KeyboardButton(text=BTN_STATS), KeyboardButton(text=BTN_WAKE_TIME)],
            [KeyboardButton(text=BTN_MOON), KeyboardButton(text=BTN_HELP)],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )
