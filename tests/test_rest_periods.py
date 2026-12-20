import unittest

from src.rules import check_rest_periods
from src.scheduler import generate_schedules


class TestRestPeriods(unittest.TestCase):

    def setUp(self):
        self.days = ["Monday", "Tuesday"]

    def test_valid_rest(self):
        schedule = {
            "Monday": {"day": (1,), "night": (2,)},
            "Tuesday": {"day": (1,), "night": (2,)}
        }

        self.assertTrue(
            check_rest_periods(schedule, self.days)
        )

    def test_invalid_rest(self):
        schedule = {
            "Monday": {"day": (1,), "night": (2,)},
            "Tuesday": {"day": (2,), "night": (1,)}
        }

        self.assertFalse(
            check_rest_periods(schedule, self.days)
        )

    def test_rule_configuration(self):
        config = {
            "doctors": [
                {"id": 1, "name": "Adam"},
                {"id": 2, "name": "Barbora"}
            ],
            "days": self.days,
            "shifts": {"day": 1, "night": 1},
            "rules": {"no_day_after_night": True}
        }

        self.assertEqual(
            len(list(generate_schedules(config))), 2
        )

        config["rules"]["no_day_after_night"] = False

        self.assertEqual(
            len(list(generate_schedules(config))), 4
        )


if __name__ == "__main__":
    unittest.main()