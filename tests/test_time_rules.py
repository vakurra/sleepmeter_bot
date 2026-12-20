import unittest
from datetime import datetime, timezone

from backend.domain.time import (
    get_local_date,
    get_local_datetime,
    get_period_dates,
    validate_reminder_time,
    validate_utc_offset,
)


class TimeRulesTests(unittest.TestCase):
    """Проверяет общие fixed-offset правила проекта."""

    def test_local_datetime_crosses_utc_day_boundary(self):
        """Проверяет переход локальной даты через полночь."""

        now = datetime(2026, 12, 20, 21, 30, tzinfo=timezone.utc)

        self.assertEqual(
            get_local_datetime(3, now=now).isoformat(),
            "2026-12-21T00:30:00+00:00",
        )
        self.assertEqual(
            get_local_date(-6, now=now).isoformat(),
            "2026-12-20",
        )

    def test_period_uses_same_local_date_helper(self):
        """Проверяет границы 7-дневного локального периода."""

        now = datetime(2026, 12, 20, 21, 30, tzinfo=timezone.utc)

        self.assertEqual(
            tuple(value.isoformat() for value in get_period_dates(3, 7, now=now)),
            ("2026-12-15", "2026-12-21"),
        )

    def test_utc_offset_keeps_existing_boundaries(self):
        """Проверяет согласованный диапазон integer utc_offset."""

        self.assertEqual(validate_utc_offset(-6), -6)
        self.assertEqual(validate_utc_offset(12), 12)
        self.assertIsNone(validate_utc_offset(None))

        with self.assertRaises(ValueError):
            validate_utc_offset(-7)

        with self.assertRaises(ValueError):
            validate_utc_offset(13)

    def test_reminder_time_keeps_existing_format_rules(self):
        """Проверяет текущую валидацию времени напоминания."""

        self.assertEqual(validate_reminder_time("07:30"), "07:30")
        self.assertIsNone(validate_reminder_time(None))

        with self.assertRaises(ValueError):
            validate_reminder_time("7:30")

        with self.assertRaises(ValueError):
            validate_reminder_time("24:00")
