import unittest

from src.rules import is_available


class TestTimeRules(unittest.TestCase):

    def test_weekday_exception(self):
        doctor = {
            "unavailable_days": ["Monday"],
            "weekday_exceptions": ["2027-01-25"]
        }

        self.assertTrue(
            is_available(doctor, "2027-01-25", "day")
        )

        self.assertFalse(
            is_available(doctor, "2027-01-18", "day")
        )

    def test_exception_with_unavailable_date(self):
        doctor = {
            "unavailable_days": ["Monday"],
            "weekday_exceptions": ["2027-01-25"],
            "unavailable_dates": ["2027-01-25"]
        }

        self.assertFalse(
            is_available(doctor, "2027-01-25", "day")
        )

    def test_shift_period(self):
        doctor = {
            "shift_periods": [
                {
                    "from": "2027-01-18",
                    "to": "2027-01-25",
                    "allowed_shifts": ["day"]
                }
            ]
        }

        self.assertTrue(
            is_available(doctor, "2027-01-25", "day")
        )

        self.assertFalse(
            is_available(doctor, "2027-01-25", "night")
        )

        self.assertTrue(
            is_available(doctor, "2027-01-26", "night")
        )

    def test_combined_shift_restrictions(self):
        doctor = {
            "allowed_shifts": ["night"],
            "shift_periods": [
                {
                    "from": "2027-01-18",
                    "to": "2027-01-25",
                    "allowed_shifts": ["day"]
                }
            ]
        }

        self.assertFalse(
            is_available(doctor, "2027-01-25", "day")
        )

        self.assertFalse(
            is_available(doctor, "2027-01-25", "night")
        )


if __name__ == "__main__":
    unittest.main()