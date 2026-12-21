import unittest

from src.calendar_utils import generate_days
from src.config import get_shift_counts
from src.rules import is_available
from src.scheduler import generate_schedules


class TestStaffing(unittest.TestCase):

    def setUp(self):
        self.config = {
            "doctors": [
                {
                    "id": 1,
                    "unavailable_periods": [
                        {
                            "from": "2027-01-09",
                            "to": "2027-01-10"
                        }
                    ]
                },
                {"id": 2},
                {"id": 3}
            ],
            "days": generate_days("2027-01-08", 3),
            "shifts": {"day": 2, "night": 1},
            "shifts_by_weekday": {
                "Saturday": {"day": 1},
                "Sunday": {"day": 1}
            }
        }

    def test_vacation_period(self):
        doctor = self.config["doctors"][0]

        self.assertTrue(
            is_available(doctor, "2027-01-08", "day")
        )

        self.assertFalse(
            is_available(doctor, "2027-01-09", "day")
        )

        self.assertFalse(
            is_available(doctor, "2027-01-10", "night")
        )

        self.assertTrue(
            is_available(doctor, "2027-01-11", "day")
        )

    def test_default_shift_counts(self):
        self.assertEqual(
            get_shift_counts(self.config, "2027-01-08"),
            (2, 1)
        )

    def test_weekend_shift_counts(self):
        self.assertEqual(
            get_shift_counts(self.config, "2027-01-09"),
            (1, 1)
        )

        self.assertEqual(
            get_shift_counts(self.config, "2027-01-10"),
            (1, 1)
        )

    def test_schedule_generation(self):
        schedules = list(generate_schedules(self.config))

        self.assertEqual(len(schedules), 12)

        for schedule in schedules:
            for day in ["2027-01-09", "2027-01-10"]:
                self.assertNotIn(1, schedule[day]["day"])
                self.assertNotIn(1, schedule[day]["night"])


if __name__ == "__main__":
    unittest.main()