import unittest

from src.rules import check_shift_limits


class TestShiftLimits(unittest.TestCase):

    def setUp(self):
        self.schedule = {
            "Monday": {"day": (2,), "night": (3,)},
            "Tuesday": {"day": (1,), "night": (3,)}
        }

        self.doctors = [
            {"id": 1, "name": "Adam"},
            {"id": 2, "name": "Barbora"},
            {"id": 3, "name": "Cyril"}
        ]

    def test_valid_limits(self):
        self.doctors[0]["min_shifts"] = 1
        self.doctors[1]["max_shifts"] = 1

        self.assertTrue(
            check_shift_limits(self.schedule, self.doctors)
        )

    def test_below_minimum(self):
        self.doctors[0]["min_shifts"] = 2

        self.assertFalse(
            check_shift_limits(self.schedule, self.doctors)
        )

    def test_above_maximum(self):
        self.doctors[2]["max_shifts"] = 1

        self.assertFalse(
            check_shift_limits(self.schedule, self.doctors)
        )

    def test_no_limits(self):
        self.assertTrue(
            check_shift_limits(self.schedule, self.doctors)
        )

    def test_unassigned_doctor(self):
        self.doctors.append({
            "id": 4,
            "name": "David",
            "min_shifts": 1
        })

        self.assertFalse(
            check_shift_limits(self.schedule, self.doctors)
        )


if __name__ == "__main__":
    unittest.main()