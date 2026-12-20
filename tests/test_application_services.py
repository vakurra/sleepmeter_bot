import unittest
from datetime import date, time
from types import SimpleNamespace, TracebackType
from unittest.mock import AsyncMock

from backend.application.profile import (
    ProfileApplicationService,
    UpdateProfileCommand,
)
from backend.application.sleep import SleepRecordApplicationService
from backend.application.statistics import StatisticsApplicationService
from backend.db.uow import UnitOfWork


class FakeUnitOfWork:
    """Минимальная fake-транзакция для unit-тестов use cases."""

    def __init__(
        self,
        *,
        user: object | None = None,
        records: list[object] | None = None,
        created: bool = True,
    ) -> None:
        self.users = SimpleNamespace(
            get_by_id=AsyncMock(return_value=user),
            update_utc_offset=lambda current, value: setattr(
                current,
                "utc_offset",
                value,
            ),
            update_reminder_time=lambda current, value: setattr(
                current,
                "reminder_time",
                value,
            ),
            update_notifications_enabled=lambda current, value: setattr(
                current,
                "notifications_enabled",
                value,
            ),
        )
        self.sleep_records = SimpleNamespace(
            save=AsyncMock(return_value=created),
            get_by_period=AsyncMock(return_value=records or []),
        )
        self.commit = AsyncMock()
        self.entered = False
        self.exit_error = None

    async def __aenter__(self) -> "FakeUnitOfWork":
        """Открывает fake-транзакцию."""

        self.entered = True
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Запоминает ошибку выхода из fake-транзакции."""

        self.exit_error = exc_type


class FakeSession:
    """Минимальная fake-сессия для проверки UoW commit/rollback."""

    def __init__(self) -> None:
        self.commit = AsyncMock()
        self.rollback = AsyncMock()
        self.exit_args = None

    async def __aenter__(self) -> "FakeSession":
        """Открывает fake-сессию."""

        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Запоминает закрытие fake-сессии."""

        self.exit_args = (exc_type, exc_value, traceback)


class ApplicationServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_sleep_use_case_calculates_and_commits_duration(self):
        """Проверяет расчёт duration и явный commit записи сна."""

        uow = FakeUnitOfWork(created=True)
        service = SleepRecordApplicationService(lambda: uow)

        result = await service.save_record(
            user_id=42,
            record_date=date(2026, 12, 20),
            sleep_start=time(23, 30),
            sleep_end=time(7, 15),
            sleep_rating=5,
        )

        self.assertTrue(result.created)
        self.assertEqual(result.duration, 465)
        uow.sleep_records.save.assert_awaited_once()
        uow.commit.assert_awaited_once_with()

    async def test_profile_use_case_updates_only_provided_fields(self):
        """Проверяет частичное обновление профиля одной транзакцией."""

        user = SimpleNamespace(
            utc_offset=3,
            reminder_time=time(7, 30),
            notifications_enabled=True,
        )
        uow = FakeUnitOfWork(user=user)
        service = ProfileApplicationService(lambda: uow)

        await service.update(
            UpdateProfileCommand(
                user_id=42,
                reminder_time=time(8, 0),
            ),
        )

        self.assertEqual(user.utc_offset, 3)
        self.assertEqual(user.reminder_time, time(8, 0))
        self.assertTrue(user.notifications_enabled)
        uow.commit.assert_awaited_once_with()

    async def test_statistics_use_case_returns_summary_and_transport_data(self):
        """Проверяет общую агрегацию и отсутствие ORM в результате."""

        user = SimpleNamespace(id=42, utc_offset=3)
        records = [
            SimpleNamespace(
                record_date=date(2026, 12, 20),
                sleep_start=time(23, 0),
                sleep_end=time(7, 0),
                sleep_duration=480,
                sleep_rating=5,
            ),
        ]
        uow = FakeUnitOfWork(user=user, records=records)
        service = StatisticsApplicationService(lambda: uow)

        result = await service.get(
            user_id=42,
            days=7,
        )

        self.assertEqual(result.period_days, 7)
        self.assertEqual(result.summary.filled_days, 1)
        self.assertEqual(result.records[0].record_date, date(2026, 12, 20))
        self.assertEqual(result.records[0].sleep_duration, 480)


class UnitOfWorkTests(unittest.IsolatedAsyncioTestCase):
    async def test_commit_is_explicit(self):
        """Проверяет, что UoW не фиксирует транзакцию при входе/выходе."""

        session = FakeSession()

        async with UnitOfWork(lambda: session) as uow:
            await uow.commit()

        session.commit.assert_awaited_once_with()
        session.rollback.assert_not_awaited()

    async def test_exception_rolls_back_transaction(self):
        """Проверяет rollback при исключении внутри UoW."""

        session = FakeSession()

        with self.assertRaisesRegex(RuntimeError, "test failure"):
            async with UnitOfWork(lambda: session):
                raise RuntimeError("test failure")

        session.commit.assert_not_awaited()
        session.rollback.assert_awaited_once_with()
