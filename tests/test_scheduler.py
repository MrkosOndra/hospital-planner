import unittest

from src.scheduler import generate_schedules


class TestScheduler(unittest.TestCase):

    def setUp(self):
        self.config = {
            "doctors": [
                {"id": 1, "name": "Adam"},
                {"id": 2, "name": "Barbora"}
            ],
            "days": ["Monday", "Tuesday"],
            "shifts": {
                "day": 1,
                "night": 1
            }
        }

    def test_schedule_count(self):
        schedules = list(generate_schedules(self.config))

        self.assertEqual(len(schedules), 4)

    def test_all_schedules(self):
        schedules = list(generate_schedules(self.config))

        a = {"day": (1,), "night": (2,)}
        b = {"day": (2,), "night": (1,)}

        expected = [
            {"Monday": a, "Tuesday": a},
            {"Monday": a, "Tuesday": b},
            {"Monday": b, "Tuesday": a},
            {"Monday": b, "Tuesday": b}
        ]

        self.assertCountEqual(schedules, expected)

    def test_insufficient_doctors(self):
        self.config["doctors"] = [
            {"id": 1, "name": "Adam"}
        ]

        schedules = list(generate_schedules(self.config))

        self.assertEqual(len(schedules), 0)


if __name__ == "__main__":
    unittest.main()