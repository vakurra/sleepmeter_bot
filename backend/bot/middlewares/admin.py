from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from backend.application.authorization import AuthorizationApplicationService


class AdminMiddleware(BaseMiddleware):
    """Пропускает пользователей с ролью ADMIN из БД."""

    async def __call__(
        self,
        handler: Callable[
            [TelegramObject, dict[str, Any]],
            Awaitable[Any],
        ],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")

        if user is None or not await AuthorizationApplicationService().is_admin(user.id):
            return None

        return await handler(event, data)
