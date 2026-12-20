import unittest
from datetime import time

from backend.domain.sleep import calculate_sleep_duration


class SleepDurationTests(unittest.TestCase):
    def test_same_day_duration(self):
        self.assertEqual(
            calculate_sleep_duration(time(22, 30), time(23, 45)),
            75,
        )

    def test_overnight_duration(self):
        self.assertEqual(
            calculate_sleep_duration(time(23, 30), time(7, 15)),
            465,
        )

    def test_equal_times_mean_full_day_transition(self):
        self.assertEqual(
            calculate_sleep_duration(time(8, 0), time(8, 0)),
            1440,
        )
