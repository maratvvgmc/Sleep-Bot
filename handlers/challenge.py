"""
Команда /challenge — статус вызова на сегодня.

Кнопка "Выполнил!" (callback "done:...") обрабатывается в handlers/morning.py —
именно там создаётся вызов и там же логичнее сразу закрывать его выполнение.
"""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message

from database import db
from keyboards.reply import BTN_CHALLENGE

router = Router()


@router.message(Command("challenge"))
@router.message(F.text == BTN_CHALLENGE)
async def cmd_challenge(message: Message):
    user = await db.get_user_by_tg_id(message.from_user.id)
    if not user:
        await message.answer("Сначала настрой бота через /start")
        return

    record = await db.get_today_record(user["id"]) or await db.get_last_record(user["id"])
    if not record or not record["challenge"]:
        await message.answer("Сегодня активного вызова пока нет — дождись утреннего сообщения 🌅")
        return

    status = "✅ выполнен" if record["challenge_done"] else "⏳ ещё не выполнен"
    await message.answer(f"🎯 <b>Вызов на сегодня:</b>\n{record['challenge']}\n\nСтатус: {status}")
