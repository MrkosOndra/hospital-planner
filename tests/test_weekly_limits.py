import unittest

from src.calendar_utils import generate_days, get_week_key
from src.rules import check_weekly_limits
from src.scheduler import generate_schedules


class TestWeeklyLimits(unittest.TestCase):

    def setUp(self):
        self.config = {
            "doctors": [
                {
                    "id": 1,
                    "weekly_limits": {
                        "day": {"min": 1}
                    }
                },
                {
                    "id": 2,
                    "weekly_limits": {
                        "night": {"max": 1}
                    }
                }
            ],
            "days": generate_days("2027-01-10", 2),
            "shifts": {"day": 1, "night": 1}
        }

    def test_different_weeks(self):
        self.assertEqual(
            len(list(generate_schedules(self.config))), 1
        )

    def test_same_week(self):
        self.config["days"] = generate_days("2027-01-11", 2)

        self.assertEqual(
            len(list(generate_schedules(self.config))), 2
        )

    def test_total_weekly_limit(self):
        self.config["days"] = generate_days("2027-01-11", 2)

        self.config["doctors"][0]["weekly_limits"] = {
            "total": {"max": 1}
        }

        self.assertEqual(
            len(list(generate_schedules(self.config))), 0
        )

    def test_unassigned_doctor(self):
        schedule = {
            "2027-01-11": {"day": (1,), "night": (2,)}
        }

        doctors = [
            {"id": 3, "weekly_limits": {"night": {"min": 1}}}
        ]

        self.assertFalse(
            check_weekly_limits(
                schedule, doctors, ["2027-01-11"]
            )
        )

    def test_week_year_transition(self):
        self.assertEqual(
            get_week_key("2027-01-01"), (2026, 53)
        )

        self.assertEqual(
            get_week_key("2027-01-04"), (2027, 1)
        )


if __name__ == "__main__":
    unittest.main()