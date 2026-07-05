"""
Команды /stats (статистика за неделю) и /dream (последняя запись о сне).
Статистика — текстовая, с эмодзи, плюс короткий вывод от ИИ (или шаблон без ключа).
"""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message

from database import db
from keyboards.reply import BTN_STATS, BTN_DREAM
from utils.gpt import generate_weekly_insight
from utils.stats_helper import build_stats, format_stats_message

router = Router()


@router.message(Command("stats"))
@router.message(F.text == BTN_STATS)
async def cmd_stats(message: Message):
    user = await db.get_user_by_tg_id(message.from_user.id)
    if not user:
        await message.answer("Сначала настрой бота через /start")
        return

    records = await db.get_records_last_n_days(user["id"], 7)
    stats = build_stats(records)

    if stats.get("empty"):
        await message.answer("Пока недостаточно данных для статистики — веди дневник хотя бы пару дней 🌙")
        return

    body = format_stats_message(stats)
    insight = await generate_weekly_insight(records)

    text = (
        f"📊 <b>Твоя статистика за неделю</b>\n\n{body}\n\n"
        f"🏅 Очков всего: <b>{user['points']}</b>\n"
        f"🔥 Текущая серия: <b>{user['streak']}</b> дней подряд\n\n"
        f"🧠 <i>{insight}</i>"
    )
    await message.answer(text)


@router.message(Command("dream"))
@router.message(F.text == BTN_DREAM)
async def cmd_dream(message: Message):
    user = await db.get_user_by_tg_id(message.from_user.id)
    if not user:
        await message.answer("Сначала настрой бота через /start")
        return

    record = await db.get_last_record(user["id"])
    if not record or not record["quality"]:
        await message.answer("У тебя пока нет ни одной записи о сне. Дождись утреннего сообщения от меня 🌙")
        return

    status = "✅ выполнен" if record["challenge_done"] else "⏳ не выполнен"
    await message.answer(
        f"📖 <b>Последняя запись</b> ({record['date']})\n\n"
        f"Качество сна: {record['quality']}/5\n\n"
        f"💭 {record['interpretation'] or 'Описание сна не было указано.'}\n\n"
        f"🎯 Вызов: {record['challenge'] or '—'}\n"
        f"Статус: {status}"
    )
