from aiogram.types import User as TelegramUser
from aiogram.utils.web_app import WebAppInitData
from fastapi import Depends, HTTPException

from backend.api.auth import get_telegram_init_data


async def get_current_user(
    init_data: WebAppInitData = Depends(get_telegram_init_data),
) -> TelegramUser:
    """Возвращает Telegram-пользователя из проверенных initData."""

    if not init_data.user:
        raise HTTPException(
            status_code=401,
            detail="Telegram user отсутствует.",
        )
    return init_data.user
