from dataclasses import dataclass
from datetime import date, time
from collections.abc import Callable

from backend.db.uow import UnitOfWork
from backend.domain.sleep import calculate_sleep_duration


@dataclass(frozen=True)
class SaveSleepRecordResult:
    """Результат сохранения записи сна для transport adapter."""

    created: bool
    duration: int


@dataclass(frozen=True)
class SleepRecordData:
    """Данные записи сна для transport adapter."""

    record_date: date
    sleep_start: time
    sleep_end: time
    sleep_duration: int
    sleep_rating: int


class SleepRecordApplicationService:
    """Координирует сохранение записи сна в одной транзакции."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork] = UnitOfWork,
    ) -> None:
        self._uow_factory = uow_factory

    async def save_record(
        self,
        *,
        user_id: int,
        record_date: date,
        sleep_start: time,
        sleep_end: time,
        sleep_rating: int,
    ) -> SaveSleepRecordResult:
        """Рассчитывает длительность и сохраняет запись атомарно."""

        duration = calculate_sleep_duration(sleep_start, sleep_end)

        async with self._uow_factory() as uow:
            created = await uow.sleep_records.save(
                user_id=user_id,
                record_date=record_date,
                sleep_start=sleep_start,
                sleep_end=sleep_end,
                sleep_duration=duration,
                sleep_rating=sleep_rating,
            )
            await uow.commit()

        return SaveSleepRecordResult(
            created=created,
            duration=duration,
        )

    async def get_record(
        self,
        *,
        user_id: int,
        record_date: date,
    ) -> SleepRecordData | None:
        """Возвращает запись сна без передачи ORM-модели в adapter."""

        async with self._uow_factory() as uow:
            record = await uow.sleep_records.get_by_date(user_id, record_date)
            if record is None:
                return None

            return SleepRecordData(
                record_date=record.record_date,
                sleep_start=record.sleep_start,
                sleep_end=record.sleep_end,
                sleep_duration=record.sleep_duration,
                sleep_rating=record.sleep_rating,
            )
