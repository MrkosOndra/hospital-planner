import unittest
from copy import deepcopy

from src.diagnostics import med_analyze_config


class TestDiagnostics(unittest.TestCase):

    def setUp(self):
        self.config = {
            "doctors": [
                {"id": 1, "name": "Adam"},
                {"id": 2, "name": "Barbora"}
            ],
            "days": ["2027-01-11", "2027-01-12"],
            "shifts": {"day": 1, "night": 1},
            "rules": {}
        }

    def test_sufficient_staff(self):
        report = med_analyze_config(self.config)

        self.assertEqual(report["problems"], [])
        self.assertEqual(report["total_required"], 4)
        self.assertEqual(report["total_capacity"], 4)

    def test_missing_day_doctors(self):
        for doctor in self.config["doctors"]:
            doctor["allowed_shifts"] = ["night"]

        report = med_analyze_config(self.config)

        self.assertTrue(any(
            "day: requires 1 doctors, only 0 available" in problem
            for problem in report["problems"]
        ))

    def test_overlapping_availability(self):
        self.config["doctors"][1]["unavailable_days"] = ["Monday"]

        report = med_analyze_config(self.config)

        self.assertTrue(any(
            "not enough different doctors" in problem
            for problem in report["problems"]
        ))

    def test_missing_qualification(self):
        self.config["rules"]["required_qualifications"] = {
            "day": {"surgery": 1}
        }

        report = med_analyze_config(self.config)

        self.assertTrue(any(
            "with surgery, only 0 available" in problem
            for problem in report["problems"]
        ))

    def test_total_capacity(self):
        for doctor in self.config["doctors"]:
            doctor["max_shifts"] = 1

        report = med_analyze_config(self.config)

        self.assertEqual(report["total_capacity"], 2)

        self.assertTrue(any(
            "Total capacity is insufficient" in problem
            for problem in report["problems"]
        ))

    def test_individual_minimum(self):
        doctor = self.config["doctors"][0]
        doctor["min_shifts"] = 2
        doctor["unavailable_days"] = ["Monday"]

        report = med_analyze_config(self.config)

        self.assertTrue(any(
            "Adam: needs at least 2 shifts" in problem
            for problem in report["problems"]
        ))

    def test_total_minimum(self):
        self.config["days"] = ["2027-01-11"]

        self.config["doctors"].append({
            "id": 3,
            "name": "Cyril"
        })

        for doctor in self.config["doctors"]:
            doctor["min_shifts"] = 1

        report = med_analyze_config(self.config)

        self.assertTrue(any(
            "Total minimum shifts" in problem
            for problem in report["problems"]
        ))

    def test_config_unchanged(self):
        original = deepcopy(self.config)

        med_analyze_config(self.config)

        self.assertEqual(self.config, original)


if __name__ == "__main__":
    unittest.main()