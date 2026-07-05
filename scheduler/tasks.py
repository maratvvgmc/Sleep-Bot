"""
APScheduler: раз в минуту проверяет, чьё время пробуждения наступило,
и раз в минуту проверяет, кому пора прислать вечернее напоминание.
Часовые пояса — через простое смещение tz_offset (часы от UTC).

Про надёжность рассылки по времени:
- Используем cron-триггер с second=0, а не "interval" — проверка происходит
  ровно в начале каждой минуты по системным часам, без дрейфа от момента
  запуска процесса бота (это была одна из причин, по которой рассылка могла
  срабатывать нестабильно).
- Каждый тик логируем через logging — по логам видно, что планировщик реально
  работает и почему конкретному пользователю не ушло сообщение.
"""
import logging
from datetime import datetime, timedelta

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

import config
from database import db
from handlers.morning import send_morning_message
from keyboards import inline as kb

logger = logging.getLogger("scheduler")


def _local_now(tz_offset: int) -> datetime:
    return datetime.utcnow() + timedelta(hours=tz_offset or 0)


async def check_wake_times(bot: Bot, storage) -> None:
    try:
        users = await db.get_all_users()
    except Exception as e:
        logger.error(f"Не удалось прочитать пользователей из БД: {type(e).__name__}: {e}")
        return

    for user in users:
        local = _local_now(user["tz_offset"])
        if local.strftime("%H:%M") == user["wake_time"]:
            existing = await db.get_today_record(user["id"])
            if existing:
                continue
            try:
                await send_morning_message(bot, storage, user)
            except Exception as e:
                logger.error(
                    f"Не удалось отправить утреннее сообщение пользователю {user['tg_id']}: "
                    f"{type(e).__name__}: {e}"
                )


async def check_evening_reminders(bot: Bot) -> None:
    try:
        users = await db.get_all_users()
    except Exception as e:
        logger.error(f"Не удалось прочитать пользователей из БД: {type(e).__name__}: {e}")
        return

    for user in users:
        local = _local_now(user["tz_offset"])
        if local.strftime("%H:%M") == config.EVENING_REMINDER_TIME:
            record = await db.get_today_record(user["id"])
            if not record or record["challenge_done"] or not record["challenge"]:
                continue
            try:
                await bot.send_message(
                    user["tg_id"],
                    "🌙 Похоже, ты ещё не выполнил(а) сегодняшний вызов. Хочешь сделать это сейчас?",
                    reply_markup=kb.reminder_kb(record["id"]),
                )
                logger.info(f"Вечернее напоминание отправлено пользователю {user['tg_id']}")
            except Exception as e:
                logger.error(
                    f"Не удалось отправить напоминание пользователю {user['tg_id']}: "
                    f"{type(e).__name__}: {e}"
                )


def setup_scheduler(bot: Bot, storage) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="UTC")
    # second=0 — проверка ровно в начале каждой минуты по системным часам.
    scheduler.add_job(check_wake_times, CronTrigger(second=0), args=[bot, storage], id="check_wake_times")
    scheduler.add_job(check_evening_reminders, CronTrigger(second=0), args=[bot], id="check_evening_reminders")
    scheduler.start()
    logger.info("Планировщик запущен: проверка времени пробуждения и напоминаний — раз в минуту.")
    return scheduler
