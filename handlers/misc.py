"""
Вспомогательные команды: /help (шпаргалка по кнопкам) и /moon (лунный день —
с приятной мотивацией на день).
"""
import random
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message

from keyboards.reply import main_menu_kb, BTN_HELP, BTN_MOON
from utils import texts
from utils.moon import get_lunar_day, get_moon_phase

router = Router()

# Список приятных мыслей и научных фактов о сне взамен скучного дисклеймера
MOON_MOTIVATIONS = [
    "✨ Сны — это отражение наших скрытых желаний и мыслей. Прислушайся к ним сегодняшней ночью.",
    "🌅 Каждая ночь — это шанс перезагрузить разум, а каждое утро — начать всё с чистого листа.",
    "🧠 Интересный факт: во время глубокого сна наш мозг буквально очищается от токсинов и раскладывает воспоминания по полочкам.",
    "💫 «Сон — это скрытая маленькая дверь, ведущая в самую потаенную комнату души» (К. Юнг).",
    "🔋 Хороший, глубокий сон сегодня — это твой главный ресурс и суперсила на весь завтрашний день.",
    "🌌 Твоё подсознание знает гораздо больше, чем кажется на первый взгляд. Дай ему время подсказать тебе ответы.",
    "🧘 Проводя ревизию своих мыслей перед сном, ты освобождаешь место для ярких и вдохновляющих утренних идей."
]


@router.message(Command("help"))
@router.message(F.text == BTN_HELP)
async def cmd_help(message: Message):
    await message.answer(texts.HELP_TEXT, reply_markup=main_menu_kb())


@router.message(Command("moon"))
@router.message(F.text == BTN_MOON)
async def cmd_moon(message: Message):
    # Твоя родная рабочая логика расчёта
    day = get_lunar_day()
    emoji, name = get_moon_phase()

    # Выбираем случайное предсказание/факт из списка
    random_fact = random.choice(MOON_MOTIVATIONS)

    # Собираем красивый ответ с динамическими данными
    await message.answer(
        f"{emoji} Сегодня <b>{day}-й лунный день</b> ({name}).\n\n"
        f"<i>{random_fact}</i>"
    )