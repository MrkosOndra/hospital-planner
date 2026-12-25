import unittest
import json

from pathlib import Path
from tempfile import TemporaryDirectory

from src.validation import validate_config
from src.config import load_config


class TestValidation(unittest.TestCase):

    def setUp(self):
        self.config = {
            "processes": 2,
            "doctors": [
                {"id": 1, "name": "Adam"},
                {"id": 2, "name": "Barbora"}
            ],
            "days": ["2027-01-11", "2027-01-12"],
            "shifts": {"day": 1, "night": 1}
        }

    def test_valid_config(self):
        self.assertIsNone(validate_config(self.config))

    def test_invalid_process_count(self):
        self.config["processes"] = 0

        with self.assertRaises(ValueError):
            validate_config(self.config)

    def test_duplicate_doctor_id(self):
        self.config["doctors"][1]["id"] = 1

        with self.assertRaises(ValueError):
            validate_config(self.config)

    def test_missing_doctor_name(self):
        del self.config["doctors"][0]["name"]

        with self.assertRaises(ValueError):
            validate_config(self.config)

    def test_duplicate_days(self):
        self.config["days"] = [
            "2027-01-11", "2027-01-11"
        ]

        with self.assertRaises(ValueError):
            validate_config(self.config)

    def test_nonconsecutive_days(self):
        self.config["days"] = [
            "2027-01-11", "2027-01-13"
        ]

        with self.assertRaises(ValueError):
            validate_config(self.config)

    def test_invalid_date(self):
        self.config["days"] = ["2027-02-30"]

        with self.assertRaises(ValueError):
            validate_config(self.config)

    def test_invalid_shift_count(self):
        self.config["shifts"]["day"] = -1

        with self.assertRaises(ValueError):
            validate_config(self.config)

    def test_invalid_weekday(self):
        self.config["shifts_by_weekday"] = {
            "InvalidDay": {"day": 1}
        }

        with self.assertRaises(ValueError):
            validate_config(self.config)

    def test_load_config(self):
        del self.config["days"]

        self.config["start_date"] = "2027-01-11"
        self.config["number_of_days"] = 2

        with TemporaryDirectory() as directory:
            path = Path(directory) / "test.json"

            path.write_text(
                json.dumps(self.config),
                encoding="utf-8"
            )

            result = load_config(path)

            self.assertEqual(
                result["days"],
                ["2027-01-11", "2027-01-12"]
            )


if __name__ == "__main__":
    unittest.main()