from aiogram import F, Router
from aiogram.types import Message

from backend.bot.services.text import TextService
from backend.bot.keyboards.inline.channel import get_channel_kb


channel_router = Router()


@channel_router.message(F.text == "Блог")
async def show_channel(message: Message, text: TextService) -> None:
    """Приглашает пользователя перейти в канал о сне."""

    await message.answer(
        text("channel-invite"),
        reply_markup=get_channel_kb(),
    )
