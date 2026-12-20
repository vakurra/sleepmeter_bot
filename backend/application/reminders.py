from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime

from backend.db.uow import UnitOfWork
from backend.domain.time import get_local_datetime


@dataclass(frozen=True)
class ReminderClaim:
    """Данные зафиксированного claim для Telegram adapter."""

    user_id: int
    local_date: date
    previous_reminder_date: date | None


class ReminderApplicationService:
    """Координирует выбор, claim и cleanup напоминаний в БД."""

    def __init__(self, uow_factory: Callable[[], UnitOfWork] = UnitOfWork) -> None:
        self._uow_factory = uow_factory

    async def get_candidate_ids(self) -> list[int]:
        """Возвращает ID пользователей с включёнными уведомлениями."""

        async with self._uow_factory() as uow:
            users = await uow.users.get_reminder_candidates()
            return [user.id for user in users]

    async def claim(
        self,
        *,
        user_id: int,
        current_utc: datetime,
    ) -> ReminderClaim | None:
        """Проверяет условия и атомарно отмечает due-напоминание."""

        async with self._uow_factory() as uow:
            user = await uow.users.get_by_id_for_update(user_id)
            if user is None or not user.notifications_enabled:
                return None

            local_datetime = get_local_datetime(user.utc_offset, now=current_utc)
            local_date = local_datetime.date()
            local_time = local_datetime.time().replace(tzinfo=None)

            if user.last_reminder_date == local_date:
                return None
            if local_time < user.reminder_time:
                return None

            record = await uow.sleep_records.get_by_date(user.id, local_date)
            if record is not None:
                user.last_reminder_date = local_date
                await uow.commit()
                return None

            previous_date = user.last_reminder_date
            user.last_reminder_date = local_date
            await uow.commit()
            return ReminderClaim(
                user_id=user.id,
                local_date=local_date,
                previous_reminder_date=previous_date,
            )

    async def release_claim(self, claim: ReminderClaim) -> None:
        """Снимает claim только если дата всё ещё принадлежит этому запуску."""

        async with self._uow_factory() as uow:
            user = await uow.users.get_by_id_for_update(claim.user_id)
            if user is None or user.last_reminder_date != claim.local_date:
                return
            user.last_reminder_date = claim.previous_reminder_date
            await uow.commit()

    async def disable_notifications(self, user_id: int) -> None:
        """Отключает уведомления для недоступного Telegram-чата."""

        async with self._uow_factory() as uow:
            user = await uow.users.get_by_id(user_id)
            if user is None:
                return
            uow.users.update_notifications_enabled(user, False)
            await uow.commit()
