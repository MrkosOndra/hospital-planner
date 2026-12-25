import unittest
from copy import deepcopy

from src.validation import validate_config


class TestRuleValidation(unittest.TestCase):

    def setUp(self):
        self.config = {
            "processes": 2,
            "doctors": [
                {"id": 1, "name": "Adam"},
                {"id": 2, "name": "Barbora"}
            ],
            "days": ["2027-01-11", "2027-01-12"],
            "shifts": {"day": 1, "night": 1},
            "rules": {}
        }

    def assert_invalid_doctor(self, fields):
        config = deepcopy(self.config)
        config["doctors"][0].update(fields)

        with self.assertRaises(ValueError):
            validate_config(config)

    def assert_invalid_rules(self, rules):
        config = deepcopy(self.config)
        config["rules"] = rules

        with self.assertRaises(ValueError):
            validate_config(config)

    def test_valid_complex_config(self):
        self.config["doctors"][0].update({
            "unavailable_days": ["Monday"],
            "unavailable_dates": ["2027-01-12"],
            "weekday_exceptions": ["2027-01-11"],
            "unavailable_periods": [
                {"from": "2027-01-15", "to": "2027-01-16"}
            ],
            "shift_periods": [
                {
                    "from": "2027-01-11",
                    "to": "2027-01-12",
                    "allowed_shifts": ["day"]
                }
            ],
            "preferred_shifts": ["day"],
            "allowed_shifts": ["day", "night"],
            "qualifications": ["surgery"],
            "min_shifts": 0,
            "max_shifts": 2,
            "max_consecutive_days": 2,
            "max_consecutive_nights": 1,
            "weekly_limits": {
                "day": {"min": 0, "max": 2}
            }
        })

        self.config["rules"] = {
            "no_day_after_night": True,
            "required_qualifications": {
                "day": {"surgery": 1}
            },
            "forbidden_pairs": [[1, 2]],
            "required_partners": [
                {"doctor_id": 1, "any_of": [2]}
            ],
            "pair_allowed_weekdays": [
                {
                    "pair": [1, 2],
                    "allowed_weekdays": ["Monday"]
                }
            ]
        }

        validate_config(self.config)

    def test_invalid_weekday(self):
        self.assert_invalid_doctor({
            "unavailable_days": ["Funday"]
        })

    def test_invalid_shifts(self):
        self.assert_invalid_doctor({
            "allowed_shifts": ["morning"]
        })

        self.assert_invalid_doctor({
            "preferred_shifts": "day"
        })

    def test_invalid_date(self):
        self.assert_invalid_doctor({
            "unavailable_dates": ["2027-02-30"]
        })

    def test_reversed_period(self):
        self.assert_invalid_doctor({
            "unavailable_periods": [
                {"from": "2027-01-12", "to": "2027-01-11"}
            ]
        })

    def test_missing_period_shifts(self):
        self.assert_invalid_doctor({
            "shift_periods": [
                {"from": "2027-01-11", "to": "2027-01-12"}
            ]
        })

    def test_invalid_shift_limits(self):
        self.assert_invalid_doctor({
            "min_shifts": 5,
            "max_shifts": 2
        })

        self.assert_invalid_doctor({"max_shifts": -1})
        self.assert_invalid_doctor({"min_shifts": True})

    def test_invalid_consecutive_limit(self):
        self.assert_invalid_doctor({
            "max_consecutive_days": -1
        })

    def test_invalid_weekly_limits(self):
        self.assert_invalid_doctor({
            "weekly_limits": {
                "morning": {"max": 2}
            }
        })

        self.assert_invalid_doctor({
            "weekly_limits": {
                "day": {"min": 3, "max": 1}
            }
        })

    def test_weekly_limits_with_legacy_days(self):
        self.config["days"] = ["Monday", "Tuesday"]

        self.assert_invalid_doctor({
            "weekly_limits": {
                "total": {"max": 2}
            }
        })

    def test_invalid_pairs(self):
        self.assert_invalid_rules({
            "forbidden_pairs": [[1, 99]]
        })

        self.assert_invalid_rules({
            "forbidden_pairs": [[1, 1]]
        })

        self.assert_invalid_rules({
            "forbidden_pairs": [[1]]
        })

    def test_invalid_required_partners(self):
        self.assert_invalid_rules({
            "required_partners": [
                {"doctor_id": 1, "any_of": [99]}
            ]
        })

        self.assert_invalid_rules({
            "required_partners": [
                {"doctor_id": 1, "any_of": [1]}
            ]
        })

        self.assert_invalid_rules({
            "required_partners": [
                {"doctor_id": 1, "any_of": []}
            ]
        })

    def test_invalid_pair_weekdays(self):
        self.assert_invalid_rules({
            "pair_allowed_weekdays": [
                {
                    "pair": [1, 2],
                    "allowed_weekdays": ["Funday"]
                }
            ]
        })

    def test_invalid_required_qualifications(self):
        self.assert_invalid_rules({
            "required_qualifications": {
                "day": {"surgery": -1}
            }
        })

        self.assert_invalid_rules({
            "required_qualifications": {
                "morning": {"surgery": 1}
            }
        })

    def test_invalid_rest_rule(self):
        self.assert_invalid_rules({
            "no_day_after_night": "true"
        })

    def test_valid_impossible_config(self):
        self.config["shifts"]["day"] = 5

        self.config["rules"] = {
            "required_qualifications": {
                "day": {"surgery": 1}
            }
        }

        validate_config(self.config)


if __name__ == "__main__":
    unittest.main()