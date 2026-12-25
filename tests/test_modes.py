import unittest

from src.modes import med_get_search_mode


class TestModes(unittest.TestCase):

    def test_default_mode(self):
        self.assertEqual(
            med_get_search_mode({}),
            ("UNLIMITED", None)
        )

    def test_unlimited_mode(self):
        config = {"mode": "UNLIMITED"}

        self.assertEqual(
            med_get_search_mode(config),
            ("UNLIMITED", None)
        )

    def test_limit_mode(self):
        config = {"mode": "LIMIT", "limit": 10}

        self.assertEqual(
            med_get_search_mode(config),
            ("LIMIT", 10)
        )

    def test_timeout_mode(self):
        config = {
            "mode": "TIMEOUT",
            "timeout_seconds": 30
        }

        self.assertEqual(
            med_get_search_mode(config),
            ("TIMEOUT", 30)
        )

    def test_invalid_mode(self):
        with self.assertRaises(ValueError):
            med_get_search_mode({"mode": "INVALID"})

    def test_invalid_limit(self):
        with self.assertRaises(ValueError):
            med_get_search_mode({
                "mode": "LIMIT",
                "limit": 0
            })

    def test_invalid_timeout(self):
        with self.assertRaises(ValueError):
            med_get_search_mode({
                "mode": "TIMEOUT",
                "timeout_seconds": 0
            })


if __name__ == "__main__":
    unittest.main()