from datetime import date, datetime, time, timedelta, timezone

from aiogram.types import User as TgUser
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import SleepRecord, User, UserRole
from backend.domain.time import get_local_datetime


class UserRepository:
    """Репозиторий пользователей и связанных admin queries."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, user_id: int) -> User | None:
        """Возвращает пользователя по Telegram ID."""

        return await self.session.scalar(select(User).where(User.id == user_id))

    async def get_by_id_for_update(self, user_id: int) -> User | None:
        """Возвращает пользователя с блокировкой строки."""

        return await self.session.scalar(
            select(User).where(User.id == user_id).with_for_update(),
        )

    async def get_all_with_stats(self):
        """Возвращает пользователей с количеством записей."""

        result = await self.session.execute(
            select(User, func.count(SleepRecord.id).label("sleep_records_count"))
            .outerjoin(SleepRecord, SleepRecord.user_id == User.id)
            .group_by(User.id)
            .order_by(User.created_at.desc()),
        )
        return result.all()

    async def get_all_with_records(self):
        """Возвращает пользователей, имеющих записи сна."""

        result = await self.session.execute(
            select(User, func.count(SleepRecord.id).label("sleep_records_count"))
            .join(SleepRecord, SleepRecord.user_id == User.id)
            .group_by(User.id)
            .order_by(User.created_at.desc()),
        )
        return result.all()

    async def get_new(self, days: int) -> list[User]:
        """Возвращает пользователей за последние N дней."""

        since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
        result = await self.session.scalars(
            select(User).where(User.created_at >= since).order_by(User.created_at.desc()),
        )
        return list(result.all())

    async def get_page_with_stats(self, *, section: str, page: int, per_page: int, days: int = 7):
        """Возвращает страницу admin списка и общее количество."""

        if section == "all":
            count_stmt = select(func.count(User.id))
            data_stmt = (
                select(User, func.count(SleepRecord.id).label("sleep_records_count"))
                .outerjoin(SleepRecord, SleepRecord.user_id == User.id)
                .group_by(User.id)
                .order_by(User.created_at.desc())
            )
        elif section == "with_records":
            count_stmt = select(func.count(User.id)).where(
                User.id.in_(select(SleepRecord.user_id).distinct()),
            )
            data_stmt = (
                select(User, func.count(SleepRecord.id).label("sleep_records_count"))
                .join(SleepRecord, SleepRecord.user_id == User.id)
                .group_by(User.id)
                .order_by(User.created_at.desc())
            )
        elif section == "new":
            since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
            count_stmt = select(func.count(User.id)).where(User.created_at >= since)
            data_stmt = (
                select(User, func.count(SleepRecord.id).label("sleep_records_count"))
                .outerjoin(SleepRecord, SleepRecord.user_id == User.id)
                .where(User.created_at >= since)
                .group_by(User.id)
                .order_by(User.created_at.desc())
            )
        else:
            raise ValueError(f"Неизвестный раздел пользователей: {section}")

        total = int((await self.session.scalar(count_stmt)) or 0)
        total_pages = max(1, (total + per_page - 1) // per_page)
        normalized_page = min(max(1, page), total_pages)
        result = await self.session.execute(
            data_stmt.offset((normalized_page - 1) * per_page).limit(per_page),
        )
        return list(result.all()), total

    async def get_admins(self) -> list[User]:
        """Возвращает пользователей с ролью ADMIN."""

        result = await self.session.scalars(
            select(User).where(User.role == UserRole.ADMIN),
        )
        return list(result.all())

    async def count_referred_by(self, campaign_name: str) -> int:
        """Возвращает количество пользователей рекламной кампании."""

        result = await self.session.scalar(
            select(func.count(User.id)).where(
                User.referred_by == campaign_name,
            ),
        )
        return int(result or 0)

    async def create(self, tg_user: TgUser, utc_offset: int, reminder_time: time, referred_by: str | None = None) -> User:
        """Создает пользователя из Telegram user."""

        return await self.create_from_fields(
            user_id=tg_user.id,
            username=tg_user.username,
            first_name=tg_user.first_name,
            utc_offset=utc_offset,
            reminder_time=reminder_time,
            referred_by=referred_by,
        )

    async def create_from_fields(self, *, user_id: int, username: str | None, first_name: str | None, utc_offset: int, reminder_time: time, referred_by: str | None = None) -> User:
        """Создает пользователя из прикладных данных."""

        local_datetime = get_local_datetime(utc_offset)
        last_reminder_date = (
            local_datetime.date()
            if local_datetime.time().replace(tzinfo=None) >= reminder_time
            else None
        )
        user = User(
            id=user_id,
            username=username,
            first_name=first_name,
            utc_offset=utc_offset,
            reminder_time=reminder_time,
            referred_by=referred_by,
            last_reminder_date=last_reminder_date,
        )
        self.session.add(user)
        await self.session.flush()
        return user

    async def get_reminder_candidates(self) -> list[User]:
        """Возвращает пользователей с включенными уведомлениями."""

        result = await self.session.scalars(select(User).where(User.notifications_enabled))
        return list(result.all())

    def update_last_reminder_date(self, user: User, reminder_date: date) -> None:
        """Обновляет дату последнего напоминания."""

        user.last_reminder_date = reminder_date

    def update_utc_offset(self, user: User, utc_offset: int) -> None:
        """Обновляет integer UTC offset."""

        user.utc_offset = utc_offset

    def update_reminder_time(self, user: User, reminder_time: time) -> None:
        """Обновляет время напоминания."""

        user.reminder_time = reminder_time

    def update_notifications_enabled(self, user: User, enabled: bool) -> None:
        """Обновляет флаг уведомлений."""

        user.notifications_enabled = enabled
