import unittest

from pydantic import ValidationError

from backend.api.schemas import (
    ProfileResponse,
    StatisticsResponse,
    UpdateProfileRequest,
    UpdateProfileResponse,
)


class UpdateProfileRequestTests(unittest.TestCase):
    def test_accepts_frontend_profile_payload(self):
        request = UpdateProfileRequest(
            utc_offset=3,
            reminder_time="07:30",
            notifications_enabled=True,
        )

        self.assertEqual(request.reminder_time, "07:30")

    def test_rejects_invalid_reminder_time(self):
        with self.assertRaises(ValidationError):
            UpdateProfileRequest(reminder_time="7:30")

    def test_rejects_unsupported_utc_offset(self):
        with self.assertRaises(ValidationError):
            UpdateProfileRequest(utc_offset=13)


class ApiResponseContractTests(unittest.TestCase):
    def test_profile_response_contract(self):
        response = ProfileResponse(
            first_name="Vadim",
            username=None,
            utc_offset=3,
            reminder_time="07:30",
            notifications_enabled=True,
        )

        self.assertEqual(response.model_dump()["reminder_time"], "07:30")

    def test_statistics_response_contract(self):
        response = StatisticsResponse(
            period_days=7,
            filled_days=1,
            average_duration=450,
            average_rating=4.5,
            records=[
                {
                    "date": "2026-12-20",
                    "sleep_start": "23:00",
                    "sleep_end": "07:00",
                    "sleep_duration": 480,
                    "sleep_rating": 5,
                },
            ],
        )

        self.assertEqual(len(response.records), 1)

    def test_update_profile_response_contract(self):
        self.assertEqual(
            UpdateProfileResponse(ok=True).model_dump(),
            {"ok": True},
        )
