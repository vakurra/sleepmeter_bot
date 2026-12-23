from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, time

from backend.application.errors import UserNotFoundError
from backend.db.uow import UnitOfWork
from backend.domain.statistics import (
    SleepStatisticsSummary,
    get_period_dates,
    summarize_records,
)


@dataclass(frozen=True)
class SleepRecordData:
    """Данные записи сна, не зависящие от ORM и transport framework."""

    record_date: date
    sleep_start: time
    sleep_end: time
    sleep_duration: int
    sleep_rating: int


@dataclass(frozen=True)
class StatisticsResult:
    """Результат сценария чтения статистики."""

    period_days: int
    summary: SleepStatisticsSummary
    records: tuple[SleepRecordData, ...]


class StatisticsApplicationService:
    """Координирует чтение записей и общую агрегацию статистики."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork] = UnitOfWork,
    ) -> None:
        self._uow_factory = uow_factory

    async def get(
        self,
        *,
        user_id: int,
        days: int,
    ) -> StatisticsResult:
        """Возвращает записи и summary за локальный период пользователя."""

        async with self._uow_factory() as uow:
            user = await uow.users.get_by_id(user_id)
            if user is None:
                raise UserNotFoundError(user_id)

            date_from, date_to = get_period_dates(user.utc_offset, days)

            records = await uow.sleep_records.get_by_period(
                user_id=user_id,
                date_from=date_from,
                date_to=date_to,
            )

        record_data = tuple(
            SleepRecordData(
                record_date=record.record_date,
                sleep_start=record.sleep_start,
                sleep_end=record.sleep_end,
                sleep_duration=record.sleep_duration,
                sleep_rating=record.sleep_rating,
            )
            for record in records
        )

        return StatisticsResult(
            period_days=days,
            summary=summarize_records(records),
            records=record_data,
        )

    async def get_all(self, *, user_id: int) -> StatisticsResult:
        """Возвращает статистику пользователя за всё время."""

        async with self._uow_factory() as uow:
            user = await uow.users.get_by_id(user_id)
            if user is None:
                raise UserNotFoundError(user_id)

            records = await uow.sleep_records.get_all(user_id)

        record_data = tuple(
            SleepRecordData(
                record_date=record.record_date,
                sleep_start=record.sleep_start,
                sleep_end=record.sleep_end,
                sleep_duration=record.sleep_duration,
                sleep_rating=record.sleep_rating,
            )
            for record in records
        )

        return StatisticsResult(
            period_days=0,
            summary=summarize_records(records),
            records=record_data,
        )
