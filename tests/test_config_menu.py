import unittest
import json

from pathlib import Path
from copy import deepcopy
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock
from contextlib import redirect_stdout
from io import StringIO

from src.config_menu import med_choose_config, med_edit_settings
from src.controller import PlannerController


class TestConfigMenu(unittest.TestCase):

    def setUp(self):
        self.config = {
            "processes": 2,
            "mode": "UNLIMITED",
            "doctors": [
                {"id": 1, "name": "Adam"},
                {"id": 2, "name": "Barbora"}
            ],
            "days": ["2027-01-11", "2027-01-12"],
            "shifts": {
                "day": 1,
                "night": 1
            },
            "rules": {}
        }

    def run_menu(self, function, answers):
        with patch("builtins.input", side_effect=answers):
            with redirect_stdout(StringIO()):
                return function()

    def test_select_configuration(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "hospital.json"

            path.write_text(
                json.dumps(self.config),
                encoding="utf-8"
            )

            config, selected_path = self.run_menu(
                lambda: med_choose_config(directory),
                ["1"]
            )

            self.assertEqual(config, self.config)
            self.assertEqual(selected_path, path.resolve())

    def test_cancel_configuration_selection(self):
        with TemporaryDirectory() as directory:
            result = self.run_menu(
                lambda: med_choose_config(directory),
                ["0"]
            )

            self.assertIsNone(result)

    def test_custom_path(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "custom.json"

            path.write_text(
                json.dumps(self.config),
                encoding="utf-8"
            )

            config, selected_path = self.run_menu(
                lambda: med_choose_config(directory),
                ["p", str(path)]
            )

            self.assertEqual(config, self.config)
            self.assertEqual(selected_path, path.resolve())

    def test_limit_settings(self):
        updated = self.run_menu(
            lambda: med_edit_settings(self.config),
            ["4", "2", "10"]
        )

        self.assertEqual(updated["processes"], 4)
        self.assertEqual(updated["mode"], "LIMIT")
        self.assertEqual(updated["limit"], 10)

        self.assertEqual(self.config["processes"], 2)
        self.assertEqual(self.config["mode"], "UNLIMITED")

    def test_timeout_settings(self):
        updated = self.run_menu(
            lambda: med_edit_settings(self.config),
            ["", "3", "30"]
        )

        self.assertEqual(updated["processes"], 2)
        self.assertEqual(updated["mode"], "TIMEOUT")
        self.assertEqual(updated["timeout_seconds"], 30)

    def test_invalid_settings(self):
        result = self.run_menu(
            lambda: med_edit_settings(self.config),
            ["0"]
        )

        self.assertIsNone(result)
        self.assertEqual(self.config["processes"], 2)

    def test_cancel_settings(self):
        result = self.run_menu(
            lambda: med_edit_settings(self.config),
            ["4", "0"]
        )

        self.assertIsNone(result)
        self.assertEqual(self.config["processes"], 2)

    def test_controller_config_reset(self):
        controller = PlannerController(self.config)

        controller.state = "FINISHED"
        controller.count = 10
        controller.best_score = 5

        updated = deepcopy(self.config)
        updated["mode"] = "LIMIT"
        updated["limit"] = 3

        self.assertTrue(
            controller.med_set_config(updated)
        )

        status = controller.get_status()

        self.assertEqual(status["state"], "IDLE")
        self.assertEqual(status["count"], 0)
        self.assertIsNone(status["best_score"])
        self.assertEqual(status["mode"], "LIMIT")
        self.assertEqual(status["mode_value"], 3)

    def test_controller_rejects_active_configuration_change(self):
        controller = PlannerController(self.config)

        controller.thread = Mock()
        controller.thread.is_alive.return_value = True

        updated = deepcopy(self.config)
        updated["processes"] = 4

        self.assertFalse(
            controller.med_set_config(updated)
        )

        self.assertEqual(
            controller.config["processes"], 2
        )


if __name__ == "__main__":
    unittest.main()