import unittest

from src.rules import check_qualifications


class TestQualifications(unittest.TestCase):

    def setUp(self):
        self.doctors = [
            {
                "id": 1,
                "name": "Adam",
                "qualifications": ["surgery", "intensive_care"]
            },
            {
                "id": 2,
                "name": "Barbora",
                "qualifications": ["surgery"]
            },
            {
                "id": 3,
                "name": "Cyril",
                "qualifications": []
            },
            {
                "id": 4,
                "name": "David",
                "qualifications": ["anesthesiology"]
            }
        ]

    def test_valid_qualification(self):
        self.assertTrue(
            check_qualifications(
                (1, 3), self.doctors, {"surgery": 1}
            )
        )

    def test_missing_qualification(self):
        self.assertFalse(
            check_qualifications(
                (3, 4), self.doctors, {"surgery": 1}
            )
        )

    def test_multiple_qualifications(self):
        self.assertTrue(
            check_qualifications(
                (1, 4), self.doctors,
                {"surgery": 1, "anesthesiology": 1}
            )
        )

    def test_insufficient_qualified_doctors(self):
        self.assertFalse(
            check_qualifications(
                (1, 3), self.doctors, {"surgery": 2}
            )
        )

    def test_no_requirements(self):
        self.assertTrue(
            check_qualifications((3, 4), self.doctors, {})
        )


if __name__ == "__main__":
    unittest.main()