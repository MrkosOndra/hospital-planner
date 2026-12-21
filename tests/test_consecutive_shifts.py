import unittest

from src.rules import check_consecutive_shifts
from src.scheduler import generate_schedules


class TestConsecutiveShifts(unittest.TestCase):

    def setUp(self):
        self.days = ["Monday", "Tuesday", "Wednesday"]

        self.doctors = [
            {"id": 1, "name": "Adam", "max_consecutive_days": 1},
            {"id": 2, "name": "Barbora", "max_consecutive_nights": 1},
            {"id": 3, "name": "Cyril"},
            {"id": 4, "name": "David"}
        ]

        self.schedule = {
            "Monday": {"day": (1,), "night": (2,)},
            "Tuesday": {"day": (3,), "night": (4,)},
            "Wednesday": {"day": (1,), "night": (2,)}
        }

    def test_valid_schedule(self):
        self.assertTrue(
            check_consecutive_shifts(
                self.schedule, self.doctors, self.days
            )
        )

    def test_too_many_work_days(self):
        self.schedule["Tuesday"]["day"] = (1,)

        self.assertFalse(
            check_consecutive_shifts(
                self.schedule, self.doctors, self.days
            )
        )

    def test_too_many_night_shifts(self):
        self.schedule["Tuesday"]["night"] = (2,)

        self.assertFalse(
            check_consecutive_shifts(
                self.schedule, self.doctors, self.days
            )
        )

    def test_schedule_generation(self):
        config = {
            "doctors": self.doctors[:3],
            "days": ["Monday", "Tuesday"],
            "shifts": {"day": 1, "night": 1}
        }

        self.assertEqual(
            len(list(generate_schedules(config))), 17
        )


if __name__ == "__main__":
    unittest.main()