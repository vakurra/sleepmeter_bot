from collections.abc import Callable
from dataclasses import dataclass
from datetime import time

from backend.application.errors import UserNotFoundError
from backend.db.uow import UnitOfWork
from backend.domain.streak import calculate_current_streak
from backend.domain.time import get_local_date


@dataclass(frozen=True)
class UpdateProfileCommand:
    """Изменения профиля, подготовленные transport adapter."""

    user_id: int
    utc_offset: int | None = None
    reminder_time: time | None = None
    notifications_enabled: bool | None = None


@dataclass(frozen=True)
class RegisterUserCommand:
    """Данные регистрации, подготовленные Telegram adapter."""

    user_id: int
    username: str | None
    first_name: str | None
    utc_offset: int
    reminder_time: time
    campaign_name: str | None = None


@dataclass(frozen=True)
class ProfileData:
    """Данные профиля для Telegram и HTTP adapters."""

    first_name: str | None
    username: str | None
    utc_offset: int
    reminder_time: time
    notifications_enabled: bool
    streak_days: int


class ProfileApplicationService:
    """Координирует изменение профиля в одной транзакции."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork] = UnitOfWork,
    ) -> None:
        self._uow_factory = uow_factory

    async def get(self, user_id: int) -> ProfileData | None:
        """Возвращает профиль без передачи ORM-модели в adapter."""

        async with self._uow_factory() as uow:
            user = await uow.users.get_by_id(user_id)
            if user is None:
                return None

            record_dates = await uow.sleep_records.get_record_dates(user_id)

            return ProfileData(
                first_name=user.first_name,
                username=user.username,
                utc_offset=user.utc_offset,
                reminder_time=user.reminder_time,
                notifications_enabled=user.notifications_enabled,
                streak_days=calculate_current_streak(
                    record_dates,
                    get_local_date(user.utc_offset),
                ),
            )

    async def update(self, command: UpdateProfileCommand) -> None:
        """Применяет переданные изменения профиля и фиксирует их атомарно."""

        async with self._uow_factory() as uow:
            user = await uow.users.get_by_id(command.user_id)
            if user is None:
                raise UserNotFoundError(command.user_id)

            if command.utc_offset is not None:
                uow.users.update_utc_offset(user, command.utc_offset)

            if command.reminder_time is not None:
                uow.users.update_reminder_time(user, command.reminder_time)

            if command.notifications_enabled is not None:
                uow.users.update_notifications_enabled(
                    user,
                    command.notifications_enabled,
                )

            await uow.commit()

    async def register(self, command: RegisterUserCommand) -> None:
        """Создает пользователя и сохраняет подтвержденную кампанию."""

        async with self._uow_factory() as uow:
            referred_by = None
            if command.campaign_name:
                ad = await uow.ads.get_by_campaign_name(command.campaign_name)
                if ad is not None:
                    referred_by = ad.campaign_name

            await uow.users.create_from_fields(
                user_id=command.user_id,
                username=command.username,
                first_name=command.first_name,
                utc_offset=command.utc_offset,
                reminder_time=command.reminder_time,
                referred_by=referred_by,
            )
            await uow.commit()
