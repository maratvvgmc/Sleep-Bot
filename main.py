"""
Точка входа бота "Утренний психолог + Трекер привычек".
Запуск: python main.py
"""
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from config import BOT_TOKEN
from database.db import init_db
from handlers import start, morning, challenge, stats, misc
from scheduler.tasks import setup_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


async def main() -> None:
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не задан. Создайте .env на основе .env.example и укажите токен.")
        return

    await init_db()
    logger.info("База данных готова.")

    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    dp.include_router(start.router)
    dp.include_router(morning.router)
    dp.include_router(challenge.router)
    dp.include_router(stats.router)
    dp.include_router(misc.router)

    # Меню "/" рядом с полем ввода — дублирует кнопки внизу экрана для удобства.
    await bot.set_my_commands([
        BotCommand(command="start", description="Начать / открыть меню"),
        BotCommand(command="dream", description="Мой последний сон"),
        BotCommand(command="challenge", description="Вызов дня"),
        BotCommand(command="stats", description="Статистика за неделю"),
        BotCommand(command="moon", description="Лунный день"),
        BotCommand(command="wake_time", description="Изменить время пробуждения"),
        BotCommand(command="help", description="Помощь"),
    ])

    setup_scheduler(bot, dp.storage)

    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Бот запущен. Ожидаю сообщения...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен.")
