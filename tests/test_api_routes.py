import unittest
from datetime import date, time
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from backend.api.dependencies.auth import get_current_user
from backend.application.profile import ProfileData
from backend.application.statistics import StatisticsResult, SleepRecordData
from backend.domain.statistics import SleepStatisticsSummary
from backend.api.app import get_profile, get_statistics, update_profile
from backend.api.auth import get_telegram_init_data
from backend.api.schemas import UpdateProfileRequest


class ApiRouteTests(unittest.IsolatedAsyncioTestCase):
    async def test_current_user_dependency_rejects_missing_telegram_user(self) -> None:
        """Проверяет сохранённый 401 для initData без Telegram user."""

        with self.assertRaises(HTTPException) as context:
            await get_current_user(SimpleNamespace(user=None))

        self.assertEqual(context.exception.status_code, 401)
        self.assertEqual(context.exception.detail, "Telegram user отсутствует.")

    async def test_get_profile_uses_profile_application_service(self) -> None:
        """Проверяет получение профиля через общий application service."""

        profile = ProfileData(
            first_name="Vadim",
            username="vadim",
            utc_offset=3,
            reminder_time=time(7, 30),
            notifications_enabled=True,
        )
        service = SimpleNamespace(get=AsyncMock(return_value=profile))
        user = SimpleNamespace(id=42)

        with patch("backend.api.app.ProfileApplicationService", return_value=service):
            result = await get_profile(user)

        self.assertEqual(result.reminder_time, "07:30")
        service.get.assert_awaited_once_with(42)

    async def test_get_profile_preserves_not_found_response(self) -> None:
        """Проверяет сохранённый 404 для неизвестного пользователя."""

        service = SimpleNamespace(get=AsyncMock(return_value=None))

        with patch("backend.api.app.ProfileApplicationService", return_value=service):
            with self.assertRaises(HTTPException) as context:
                await get_profile(SimpleNamespace(id=404))

        self.assertEqual(context.exception.status_code, 404)
        self.assertEqual(context.exception.detail, "Пользователь не найден.")

    async def test_statistics_accepts_seven_and_thirty_day_periods(self) -> None:
        """Проверяет API-контракт статистики для разрешённых периодов."""

        result = StatisticsResult(
            period_days=7,
            summary=SleepStatisticsSummary(
                filled_days=0,
                total_duration=0,
                average_duration=None,
                average_rating=None,
            ),
            records=(
                SleepRecordData(
                    record_date=date(2026, 12, 20),
                    sleep_start=time(23, 0),
                    sleep_end=time(7, 0),
                    sleep_duration=480,
                    sleep_rating=5,
                ),
            ),
        )
        service = SimpleNamespace(get=AsyncMock(return_value=result))

        with patch("backend.api.app.StatisticsApplicationService", return_value=service):
            response = await get_statistics(SimpleNamespace(id=42), days=7)

        self.assertEqual(response["period_days"], 7)
        self.assertEqual(response["records"][0]["date"], "2026-12-20")
        service.get.assert_awaited_once_with(user_id=42, days=7)

        service.get.reset_mock()
        result = StatisticsResult(
            period_days=30,
            summary=result.summary,
            records=result.records,
        )
        service.get.return_value = result
        with patch("backend.api.app.StatisticsApplicationService", return_value=service):
            response = await get_statistics(SimpleNamespace(id=42), days=30)

        self.assertEqual(response["period_days"], 30)
        service.get.assert_awaited_once_with(user_id=42, days=30)

    async def test_statistics_rejects_invalid_period(self) -> None:
        """Проверяет сохранённый 400 для неподдерживаемого периода."""

        with self.assertRaises(HTTPException) as context:
            await get_statistics(SimpleNamespace(id=42), days=14)

        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(
            context.exception.detail,
            "Допустимые периоды: 7 или 30 дней.",
        )

    async def test_profile_patch_uses_application_command(self) -> None:
        """Проверяет частичный PATCH профиля через application service."""

        service = SimpleNamespace(update=AsyncMock())
        request = UpdateProfileRequest(
            utc_offset=4,
            reminder_time="08:15",
            notifications_enabled=False,
        )

        with patch("backend.api.app.ProfileApplicationService", return_value=service):
            response = await update_profile(request, SimpleNamespace(id=42))

        self.assertEqual(response, {"ok": True})
        command = service.update.await_args.args[0]
        self.assertEqual(command.user_id, 42)
        self.assertEqual(command.utc_offset, 4)
        self.assertEqual(command.reminder_time, time(8, 15))
        self.assertFalse(command.notifications_enabled)

    async def test_invalid_authorization_header_preserves_401(self) -> None:
        """Проверяет отказ до вызова Telegram initData parser."""

        with self.assertRaises(HTTPException) as context:
            await get_telegram_init_data("Bearer token")

        self.assertEqual(context.exception.status_code, 401)
        self.assertEqual(
            context.exception.detail,
            "Некорректный Authorization header.",
        )

