import os
import logging

from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.storage.base import StorageKey

from database import db
from keyboards import inline as kb
from utils import gpt, sounds, texts

logger = logging.getLogger("morning")
router = Router()

VOICE_DIR = "voice_dreams"
os.makedirs(VOICE_DIR, exist_ok=True)


class MorningCheck(StatesGroup):
    waiting_grade = State()
    waiting_dream = State()


async def send_morning_message(bot: Bot, storage, user: dict):
    await db.create_today_record(user["id"])
    name = user["name"] or "друг"
    try:
        await bot.send_message(
            user["tg_id"],
            f"☀️ Доброе утро, {name}!\n\nКак тебе спалось сегодня? Оцени от 1 до 5:",
            reply_markup=kb.quality_kb(),
        )
    except Exception as e:
        logger.error(f"Не удалось отправить утреннее сообщение пользователю {user['tg_id']}: {e}")
        return

    key = StorageKey(bot_id=bot.id, chat_id=user["tg_id"], user_id=user["tg_id"])
    state = FSMContext(storage=storage, key=key)
    await state.set_state(MorningCheck.waiting_grade)
    logger.info(f"Утреннее сообщение отправлено пользователю {user['tg_id']} (время {user['wake_time']})")


@router.callback_query(MorningCheck.waiting_grade, F.data.startswith("quality:"))
async def process_quality(callback: CallbackQuery, state: FSMContext):
    quality = int(callback.data.split(":", 1)[1])
    user = await db.get_user_by_tg_id(callback.from_user.id)
    record = await db.get_today_record(user["id"])
    if not record:
        await db.create_today_record(user["id"])
        record = await db.get_today_record(user["id"])
    await db.update_record_quality(record["id"], quality)
    await callback.message.edit_text(f"Оценка сна: {quality}/5 ✅")
    await callback.message.answer(
        "💭 Что тебе снилось? Расскажи текстом или отправь голосовое сообщение.\n"
        "Если не помнишь сон — просто напиши «не помню»."
    )
    await state.set_state(MorningCheck.waiting_dream)
    await callback.answer()


async def _finish_dream_analysis(message: Message, state: FSMContext, dream_text: str, record_id: int):
    thinking = await message.answer("🔮 Анализирую сон...")
    result = await gpt.analyze_dream(dream_text)
    await db.update_record_analysis(record_id, dream_text, result["interpretation"], result["challenge"])

    try:
        await thinking.delete()
    except Exception:
        pass

    await message.answer(f"🌙 <b>Расшифровка сна</b>\n\n{result['interpretation']}")
    await message.answer(
        f"🎯 <b>Вызов дня</b>\n\n{result['challenge']}",
        reply_markup=kb.challenge_kb(record_id),
    )
    await message.answer(f"💛 {result['motivation']}")

    label, url = sounds.get_random_sound()
    await message.answer(f"{label} Немного расслабляющего звука на фон:\n{url}")

    await state.clear()


@router.message(MorningCheck.waiting_dream, F.voice)
async def process_dream_voice(message: Message, state: FSMContext, bot: Bot):
    user = await db.get_user_by_tg_id(message.from_user.id)
    record = await db.get_today_record(user["id"])

    file = await bot.get_file(message.voice.file_id)
    file_path = os.path.join(VOICE_DIR, f"{record['id']}.ogg")
    await bot.download_file(file.file_path, destination=file_path)
    await db.set_voice_file(record["id"], file_path)

    await message.answer("🎧 Слушаю голосовое...")
    text = await gpt.transcribe_voice(file_path)

    if not text:
        await message.answer(
            "Голосовое сохранено, но расшифровка текста недоступна (нет ключа ИИ или он не настроен). "
            "Хочешь, опиши сон парой слов текстом?"
        )
        await db.update_record_analysis(
            record["id"], None, "—", "Сделай сегодня что-то приятное для себя."
        )
        await state.clear()
        return

    await _finish_dream_analysis(message, state, text, record["id"])


@router.message(MorningCheck.waiting_dream, F.text)
async def process_dream_text(message: Message, state: FSMContext):
    user = await db.get_user_by_tg_id(message.from_user.id)
    record = await db.get_today_record(user["id"])
    await _finish_dream_analysis(message, state, message.text, record["id"])


@router.callback_query(F.data.startswith("done:"))
async def process_done(callback: CallbackQuery):
    record_id = int(callback.data.split(":", 1)[1])
    user = await db.get_user_by_tg_id(callback.from_user.id)
    streak, points = await db.mark_challenge_done(user["id"], record_id)
    text = f"Отлично! Ты молодец! 🌟 +10 очков (всего: {points})"
    badge = texts.check_achievement(streak)
    if badge:
        text += f"\n\n{badge}"
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    await callback.message.answer(text)
    await callback.answer()


@router.message(Command("test_morning"))
async def cmd_test_morning(message: Message, state: FSMContext, bot: Bot):
    """Отладочная команда: мгновенно запускает утренний сценарий, не дожидаясь времени пробуждения."""
    user = await db.get_user_by_tg_id(message.from_user.id)
    if not user:
        await message.answer("Сначала пройди регистрацию через /start")
        return
    await send_morning_message(bot, state.storage, user)
