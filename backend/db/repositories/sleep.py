from datetime import date, time

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import SleepRecord


class SleepRecordRepository:
    """Репозиторий записей сна."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_date(self, user_id: int, record_date: date) -> SleepRecord | None:
        """Возвращает запись пользователя за дату."""

        return await self.session.scalar(
            select(SleepRecord).where(
                SleepRecord.user_id == user_id,
                SleepRecord.record_date == record_date,
            ),
        )

    async def save(
        self,
        user_id: int,
        record_date: date,
        sleep_start: time,
        sleep_end: time,
        sleep_duration: int,
        sleep_rating: int,
    ) -> bool:
        """Создает или обновляет запись в текущей транзакции."""

        record = await self.get_by_date(user_id, record_date)
        created = record is None
        if created:
            record = SleepRecord(user_id=user_id, record_date=record_date)
            self.session.add(record)

        record.sleep_start = sleep_start
        record.sleep_end = sleep_end
        record.sleep_duration = sleep_duration
        record.sleep_rating = sleep_rating
        return created

    async def get_by_period(
        self,
        user_id: int,
        date_from: date,
        date_to: date,
    ) -> list[SleepRecord]:
        """Возвращает записи пользователя за период."""

        result = await self.session.execute(
            select(SleepRecord)
            .where(
                SleepRecord.user_id == user_id,
                SleepRecord.record_date >= date_from,
                SleepRecord.record_date <= date_to,
            )
            .order_by(SleepRecord.record_date),
        )
        return list(result.scalars().all())

    async def get_all(self, user_id: int) -> list[SleepRecord]:
        """Возвращает все записи пользователя."""

        result = await self.session.execute(
            select(SleepRecord)
            .where(SleepRecord.user_id == user_id)
            .order_by(SleepRecord.record_date),
        )
        return list(result.scalars().all())

    async def get_record_dates(self, user_id: int) -> list[date]:
        """Возвращает даты записей пользователя в обратном порядке."""

        result = await self.session.scalars(
            select(SleepRecord.record_date)
            .where(SleepRecord.user_id == user_id)
            .order_by(SleepRecord.record_date.desc()),
        )
        return list(result.all())

    async def count_created_on(self, record_date: date) -> int:
        """Возвращает количество записей, созданных в указанную дату."""

        result = await self.session.scalar(
            select(func.count(SleepRecord.id)).where(
                func.date(SleepRecord.created_at) == record_date,
            ),
        )
        return int(result or 0)
