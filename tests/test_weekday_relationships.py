import unittest

from src.rules import check_relationships
from src.scheduler import generate_schedules


class TestWeekdayRelationships(unittest.TestCase):

    def setUp(self):
        self.rules = {
            "pair_allowed_weekdays": [
                {
                    "pair": [1, 2],
                    "allowed_weekdays": ["Saturday", "Sunday"]
                }
            ]
        }

    def test_forbidden_weekday(self):
        self.assertFalse(
            check_relationships((1, 2), self.rules, "Friday")
        )

    def test_allowed_weekend(self):
        self.assertTrue(
            check_relationships((1, 2), self.rules, "Saturday")
        )

        self.assertTrue(
            check_relationships((1, 2), self.rules, "Sunday")
        )

    def test_other_pair(self):
        self.assertTrue(
            check_relationships((1, 3), self.rules, "Friday")
        )

    def test_missing_day(self):
        with self.assertRaises(ValueError):
            check_relationships((1, 2), self.rules)

    def test_schedule_generation(self):
        config = {
            "doctors": [
                {"id": 1},
                {"id": 2},
                {"id": 3}
            ],
            "days": ["Friday", "Saturday"],
            "shifts": {"day": 2, "night": 1},
            "rules": self.rules
        }

        self.assertEqual(
            len(list(generate_schedules(config))), 6
        )


if __name__ == "__main__":
    unittest.main()