import unittest

from src.scheduler import (
    check_schedule,
    build_daily_options,
    search_schedules,
    generate_schedules
)


class TestBacktracking(unittest.TestCase):

    def setUp(self):
        self.config = {
            "doctors": [
                {"id": 1, "min_shifts": 2},
                {"id": 2},
                {"id": 3}
            ],
            "days": ["2027-01-11", "2027-01-12"],
            "shifts": {"day": 1, "night": 1}
        }

        self.partial_schedule = {
            "2027-01-11": {"day": (1,), "night": (2,)}
        }

    def test_partial_minimum(self):
        self.assertTrue(
            check_schedule(
                self.config,
                self.partial_schedule,
                ["2027-01-11"],
                False
            )
        )

    def test_complete_minimum(self):
        schedule = {
            "2027-01-11": {"day": (1,), "night": (2,)},
            "2027-01-12": {"day": (2,), "night": (3,)}
        }

        self.assertFalse(
            check_schedule(
                self.config,
                schedule,
                self.config["days"],
                True
            )
        )

    def test_partial_maximum(self):
        self.config["doctors"][0]["min_shifts"] = 0
        self.config["doctors"][0]["max_shifts"] = 0

        self.assertFalse(
            check_schedule(
                self.config,
                self.partial_schedule,
                ["2027-01-11"],
                False
            )
        )

    def test_schedule_count(self):
        self.assertEqual(
            len(list(generate_schedules(self.config))), 16
        )

    def test_split_search(self):
        options = build_daily_options(self.config)
        first_day = self.config["days"][0]

        results = []

        for option in options[0]:
            branch = {first_day: option}

            results.extend(
                search_schedules(
                    self.config, options, 1, branch
                )
            )

        expected = list(generate_schedules(self.config))

        self.assertCountEqual(results, expected)


if __name__ == "__main__":
    unittest.main()