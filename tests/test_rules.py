import unittest

from src.rules import is_available


class TestRules(unittest.TestCase):

    def test_default_availability(self):
        doctor = {"id": 1, "name": "Adam"}

        self.assertTrue(is_available(doctor, "Monday", "day"))

    def test_unavailable_day(self):
        doctor = {
            "id": 1,
            "name": "Adam",
            "unavailable_days": ["Monday"]
        }

        self.assertFalse(is_available(doctor, "Monday", "day"))
        self.assertTrue(is_available(doctor, "Tuesday", "day"))

    def test_allowed_shifts(self):
        doctor = {
            "id": 3,
            "name": "Cyril",
            "allowed_shifts": ["night"]
        }

        self.assertFalse(is_available(doctor, "Monday", "day"))
        self.assertTrue(is_available(doctor, "Monday", "night"))


if __name__ == "__main__":
    unittest.main()