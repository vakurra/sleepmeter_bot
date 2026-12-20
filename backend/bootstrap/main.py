import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from redis.asyncio import Redis
from backend.bot.middlewares.global_action import GlobalActionMiddleware
from backend.bot.middlewares.throttling import ThrottlingMiddleware
from backend.bot.middlewares.localization import LocalizationMiddleware

from backend.bot.commands import set_bot_commands
from backend.config.settings import BOT_TOKEN, REDIS_HOST, REDIS_PORT
from backend.bot.handlers import get_routers
from backend.db.session import engine
from backend.bot.services.text import TextService


text_service = TextService()
logger = logging.getLogger(__name__)

# Создание бота
bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)

redis = Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
)

storage = RedisStorage(redis=redis)

dp = Dispatcher(storage=storage)
dp.message.outer_middleware(GlobalActionMiddleware())
dp.message.outer_middleware(ThrottlingMiddleware())
dp.message.outer_middleware(LocalizationMiddleware(text_service))
dp.callback_query.middleware(LocalizationMiddleware(text_service))



# Подключение роутеров команд
for router in get_routers():
    dp.include_router(router)


async def main():
    try:
        await set_bot_commands(bot)
        await dp.start_polling(bot)

    except Exception:
        logger.exception("Критическая ошибка: бот остановлен")
        raise

    finally:
        await engine.dispose()
        await bot.session.close()
        await redis.aclose()


if __name__ == "__main__":
    asyncio.run(main())
