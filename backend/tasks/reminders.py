import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from redis.asyncio import Redis

from backend.bot.reminders import process_reminders
from backend.config.settings import BOT_TOKEN, REDIS_HOST, REDIS_PORT


logger = logging.getLogger(__name__)


async def process_reminders_task() -> None:
    """Создаёт локальные Telegram/FSM зависимости для одного запуска."""

    redis = Redis(host=REDIS_HOST, port=REDIS_PORT)
    lock = redis.lock(
        "sleepmeter:celery:reminders:lock",
        timeout=300,
        blocking=False,
    )

    if not await lock.acquire():
        logger.info("Пропускаем запуск reminders: другой Worker уже работает")
        await redis.aclose()
        return

    bot: Bot | None = None
    try:
        storage = RedisStorage(redis=redis)
        bot = Bot(
            token=BOT_TOKEN,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        dispatcher = Dispatcher(storage=storage)
        await process_reminders(bot, dispatcher)
    finally:
        if bot is not None:
            await bot.session.close()
        await lock.release()
        await redis.aclose()
