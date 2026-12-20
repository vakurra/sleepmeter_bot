import unittest
from datetime import date

from backend.bot.parsers import parse_date, parse_duration, parse_time


class ParserTests(unittest.TestCase):
    def test_parse_time_accepts_single_digit_hour(self):
        self.assertEqual(parse_time("7:05").isoformat(), "07:05:00")

    def test_parse_time_rejects_invalid_value(self):
        with self.assertRaises(ValueError):
            parse_time("24:00")

    def test_parse_duration_accepts_text_and_clock_formats(self):
        self.assertEqual(parse_duration("7 ч 30 м"), 450)
        self.assertEqual(parse_duration("07:30"), 450)

    def test_parse_duration_rejects_out_of_range_value(self):
        with self.assertRaises(ValueError):
            parse_duration("17ч")

    def test_parse_date_expands_two_digit_year(self):
        self.assertEqual(parse_date("05.07.26"), date(2026, 7, 5))
