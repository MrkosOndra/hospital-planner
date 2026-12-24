import unittest

from src.scheduler import generate_schedules
from src.parallel import generate_parallel_schedules


class TestParallel(unittest.TestCase):

    def setUp(self):
        self.config = {
            "doctors": [
                {"id": 1},
                {"id": 2}
            ],
            "days": ["Monday", "Tuesday"],
            "shifts": {"day": 1, "night": 1}
        }

    def test_parallel_matches_serial(self):
        expected = list(generate_schedules(self.config))

        actual = list(
            generate_parallel_schedules(self.config, 2)
        )

        self.assertCountEqual(actual, expected)

    def test_single_process(self):
        results = list(
            generate_parallel_schedules(self.config, 1)
        )

        self.assertEqual(len(results), 4)

    def test_more_processes_than_branches(self):
        results = list(
            generate_parallel_schedules(self.config, 8)
        )

        self.assertEqual(len(results), 4)

    def test_insufficient_doctors(self):
        self.config["doctors"] = [{"id": 1}]

        results = list(
            generate_parallel_schedules(self.config, 2)
        )

        self.assertEqual(len(results), 0)

    def test_impossible_shift_limit(self):
        self.config["doctors"][0]["min_shifts"] = 3

        results = list(
            generate_parallel_schedules(self.config, 2)
        )

        self.assertEqual(len(results), 0)

    def test_invalid_process_count(self):
        with self.assertRaises(ValueError):
            list(generate_parallel_schedules(self.config, 0))


if __name__ == "__main__":
    unittest.main()