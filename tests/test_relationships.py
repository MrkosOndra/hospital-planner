import unittest

from src.rules import check_relationships


class TestRelationships(unittest.TestCase):

    def setUp(self):
        self.rules = {
            "forbidden_pairs": [[1, 2]],
            "required_partners": [
                {
                    "doctor_id": 4,
                    "any_of": [1, 3]
                }
            ]
        }

    def test_forbidden_pair(self):
        self.assertFalse(
            check_relationships((1, 2), self.rules)
        )

    def test_valid_partner(self):
        self.assertTrue(
            check_relationships((1, 4), self.rules)
        )

    def test_alternative_partner(self):
        self.assertTrue(
            check_relationships((3, 4), self.rules)
        )

    def test_missing_partner(self):
        self.assertFalse(
            check_relationships((2, 4), self.rules)
        )

    def test_no_relationship_requirements(self):
        self.assertTrue(
            check_relationships((1, 2), {})
        )


if __name__ == "__main__":
    unittest.main()