from collections.abc import Callable

from backend.db.uow import UnitOfWork
from backend.db.models import UserRole


class AuthorizationApplicationService:
    """Проверяет административные права по роли пользователя в БД."""

    def __init__(self, uow_factory: Callable[[], UnitOfWork] = UnitOfWork) -> None:
        self._uow_factory = uow_factory

    async def is_admin(self, user_id: int) -> bool:
        """Возвращает true только для роли ADMIN из локальной БД."""

        async with self._uow_factory() as uow:
            user = await uow.users.get_by_id(user_id)
            return user is not None and user.role == UserRole.ADMIN
