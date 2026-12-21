import unittest

from src.calendar_utils import generate_days, get_weekday
from src.rules import is_available


class TestCalendar(unittest.TestCase):

    def test_generate_days(self):
        days = generate_days("2026-12-21", 3)

        self.assertEqual(days, [
            "2026-12-21",
            "2026-12-22",
            "2026-12-23"
        ])

    def test_year_transition(self):
        days = generate_days("2026-12-31", 3)

        self.assertEqual(days, [
            "2026-12-31",
            "2027-01-01",
            "2027-01-02"
        ])

    def test_get_weekday(self):
        self.assertEqual(
            get_weekday("2026-12-21"), "Monday"
        )

    def test_old_day_format(self):
        self.assertEqual(
            get_weekday("Monday"), "Monday"
        )

    def test_weekly_unavailability(self):
        doctor = {
            "id": 1,
            "unavailable_days": ["Monday"]
        }

        self.assertFalse(
            is_available(doctor, "2026-12-21", "day")
        )

        self.assertFalse(
            is_available(doctor, "2026-12-28", "day")
        )

    def test_specific_date_unavailability(self):
        doctor = {
            "id": 2,
            "unavailable_dates": ["2026-12-22"]
        }

        self.assertFalse(
            is_available(doctor, "2026-12-22", "day")
        )

        self.assertTrue(
            is_available(doctor, "2026-12-29", "day")
        )


if __name__ == "__main__":
    unittest.main()