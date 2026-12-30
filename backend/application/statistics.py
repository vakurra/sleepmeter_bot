from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, time
from typing import Literal

from backend.application.errors import UserNotFoundError
from backend.db.uow import UnitOfWork
from backend.domain.statistics import SleepStatisticsSummary, summarize_records
from backend.domain.time import get_calendar_month_dates, get_calendar_week_dates


StatisticsPeriod = Literal["week", "month"]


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
    period: StatisticsPeriod = "week"
    period_start: date | None = None
    period_end: date | None = None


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
        period: StatisticsPeriod,
        year: int | None = None,
        month: int | None = None,
        week_start: date | None = None,
    ) -> StatisticsResult:
        """Возвращает записи и summary за календарный период пользователя."""

        async with self._uow_factory() as uow:
            user = await uow.users.get_by_id(user_id)
            if user is None:
                raise UserNotFoundError(user_id)

            if period == "week":
                if year is not None or month is not None:
                    raise ValueError("Для недели нельзя передавать год или месяц")
                date_from, date_to = get_calendar_week_dates(
                    user.utc_offset,
                    week_start=week_start,
                )
            elif period == "month":
                if (year is None) != (month is None) or week_start is not None:
                    raise ValueError("Год и месяц должны передаваться вместе")
                date_from, date_to = get_calendar_month_dates(
                    user.utc_offset,
                    year=year,
                    month=month,
                )
            else:
                raise ValueError("Неизвестный период статистики")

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
            period_days=(date_to - date_from).days + 1,
            summary=summarize_records(records),
            records=record_data,
            period=period,
            period_start=date_from,
            period_end=date_to,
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
