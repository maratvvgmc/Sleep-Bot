from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardMarkup

WAKE_PRESETS = ["06:00", "06:30", "07:00", "07:30", "08:00", "08:30", "09:00"]


def wake_time_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for t in WAKE_PRESETS:
        builder.button(text=t, callback_data=f"wake:{t}")
    builder.button(text="✏️ Своё время", callback_data="wake:custom")
    builder.adjust(3)
    return builder.as_markup()


def quality_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    labels = ["1 😴", "2 🙁", "3 😐", "4 🙂", "5 🤩"]
    for i, label in enumerate(labels, start=1):
        builder.button(text=label, callback_data=f"quality:{i}")
    builder.adjust(5)
    return builder.as_markup()


def challenge_kb(record_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Выполнил!", callback_data=f"done:{record_id}")
    return builder.as_markup()


def reminder_kb(record_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🔄 Сделать сейчас", callback_data=f"done:{record_id}")
    return builder.as_markup()
