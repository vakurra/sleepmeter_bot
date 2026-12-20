import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from backend.domain.statistics import get_period_dates, summarize_records


class SleepStatisticsTests(unittest.TestCase):
    def test_period_uses_user_local_date(self):
        date_from, date_to = get_period_dates(
            utc_offset=3,
            days=7,
            now=datetime(2026, 12, 20, 21, 30, tzinfo=timezone.utc),
        )

        self.assertEqual(date_from.isoformat(), "2026-12-15")
        self.assertEqual(date_to.isoformat(), "2026-12-21")

    def test_summary_is_shared_between_api_and_bot(self):
        records = [
            SimpleNamespace(sleep_duration=420, sleep_rating=4),
            SimpleNamespace(sleep_duration=480, sleep_rating=5),
        ]

        summary = summarize_records(records)

        self.assertEqual(summary.filled_days, 2)
        self.assertEqual(summary.total_duration, 900)
        self.assertEqual(summary.average_duration, 450)
        self.assertEqual(summary.average_rating, 4.5)

    def test_empty_summary_has_no_averages(self):
        summary = summarize_records([])

        self.assertEqual(summary.filled_days, 0)
        self.assertIsNone(summary.average_duration)
        self.assertIsNone(summary.average_rating)
