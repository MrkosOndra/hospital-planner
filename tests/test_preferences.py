import unittest

from src.preferences import calculate_preference_score
from src.scheduler import generate_schedules


class TestPreferences(unittest.TestCase):

    def setUp(self):
        self.doctors = [
            {"id": 1, "preferred_shifts": ["day"]},
            {"id": 2, "preferred_shifts": ["night"]}
        ]

        self.a = {"day": (1,), "night": (2,)}
        self.b = {"day": (2,), "night": (1,)}

    def test_perfect_preferences(self):
        schedule = {
            "Monday": self.a,
            "Tuesday": self.a
        }

        self.assertEqual(
            calculate_preference_score(schedule, self.doctors), 4
        )

    def test_no_matching_preferences(self):
        schedule = {
            "Monday": self.b,
            "Tuesday": self.b
        }

        self.assertEqual(
            calculate_preference_score(schedule, self.doctors), 0
        )

    def test_partial_preferences(self):
        schedule = {
            "Monday": self.a,
            "Tuesday": self.b
        }

        self.assertEqual(
            calculate_preference_score(schedule, self.doctors), 2
        )

    def test_no_preferences(self):
        doctors = [{"id": 1}, {"id": 2}]
        schedule = {"Monday": self.a}

        self.assertEqual(
            calculate_preference_score(schedule, doctors), 0
        )

    def test_preferences_do_not_filter_schedules(self):
        config = {
            "doctors": self.doctors,
            "days": ["Monday", "Tuesday"],
            "shifts": {"day": 1, "night": 1}
        }

        schedules = list(generate_schedules(config))

        scores = [
            calculate_preference_score(schedule, self.doctors)
            for schedule in schedules
        ]

        self.assertCountEqual(scores, [4, 2, 2, 0])


if __name__ == "__main__":
    unittest.main()