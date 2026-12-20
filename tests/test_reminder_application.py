import unittest
from datetime import date, datetime, time, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

from backend.application.reminders import ReminderApplicationService


class FakeUnitOfWork:
    """Минимальная fake-транзакция для reminder use case."""

    def __init__(self, user=None, record=None, candidates=None) -> None:
        self.user = user
        self.users = SimpleNamespace(
            get_by_id_for_update=AsyncMock(return_value=user),
            get_by_id=AsyncMock(return_value=user),
            get_reminder_candidates=AsyncMock(return_value=candidates or []),
            update_notifications_enabled=lambda current, enabled: setattr(
                current,
                "notifications_enabled",
                enabled,
            ),
        )
        self.sleep_records = SimpleNamespace(
            get_by_date=AsyncMock(return_value=record),
        )
        self.commit = AsyncMock()

    async def __aenter__(self) -> "FakeUnitOfWork":
        """Открывает fake-транзакцию."""

        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        """Закрывает fake-транзакцию."""


class ReminderApplicationTests(unittest.IsolatedAsyncioTestCase):
    async def test_claim_marks_due_user_before_transport_send(self) -> None:
        """Проверяет due-условия и фиксацию claim в application layer."""

        user = SimpleNamespace(
            id=42,
            notifications_enabled=True,
            utc_offset=0,
            reminder_time=time.min,
            last_reminder_date=None,
        )
        uow = FakeUnitOfWork(user=user)
        service = ReminderApplicationService(lambda: uow)

        claim = await service.claim(
            user_id=42,
            current_utc=datetime(2026, 12, 20, 1, tzinfo=timezone.utc),
        )

        self.assertIsNotNone(claim)
        self.assertEqual(claim.local_date, date(2026, 12, 20))
        self.assertIsNone(claim.previous_reminder_date)
        self.assertEqual(user.last_reminder_date, date(2026, 12, 20))
        uow.commit.assert_awaited_once_with()

    async def test_claim_marks_existing_record_without_sending_claim(self) -> None:
        """Проверяет сохранённое поведение при уже существующей записи сна."""

        user = SimpleNamespace(
            id=42,
            notifications_enabled=True,
            utc_offset=0,
            reminder_time=time.min,
            last_reminder_date=None,
        )
        uow = FakeUnitOfWork(user=user, record=object())
        service = ReminderApplicationService(lambda: uow)

        claim = await service.claim(
            user_id=42,
            current_utc=datetime(2026, 12, 20, 1, tzinfo=timezone.utc),
        )

        self.assertIsNone(claim)
        self.assertEqual(user.last_reminder_date, date(2026, 12, 20))
        uow.commit.assert_awaited_once_with()

    async def test_release_claim_restores_previous_date(self) -> None:
        """Проверяет возврат claim только для актуальной даты."""

        user = SimpleNamespace(
            id=42,
            last_reminder_date=date(2026, 12, 20),
        )
        uow = FakeUnitOfWork(user=user)
        service = ReminderApplicationService(lambda: uow)

        from backend.application.reminders import ReminderClaim

        await service.release_claim(
            ReminderClaim(42, date(2026, 12, 20), date(2026, 12, 19)),
        )

        self.assertEqual(user.last_reminder_date, date(2026, 12, 19))
        uow.commit.assert_awaited_once_with()

