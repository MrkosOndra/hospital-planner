import unittest
from time import sleep, monotonic
from unittest.mock import patch

from src.controller import PlannerController


def wait_without_results(
    config, process_count, control, on_event
):
    deadline = monotonic() + 5

    while not control.is_stopped() and monotonic() < deadline:
        sleep(0.01)

    yield from ()


class TestControllerModes(unittest.TestCase):

    def setUp(self):
        self.config = {
            "processes": 2,
            "doctors": [
                {
                    "id": 1,
                    "name": "Adam",
                    "preferred_shifts": ["day"]
                },
                {
                    "id": 2,
                    "name": "Barbora",
                    "preferred_shifts": ["night"]
                }
            ],
            "days": ["2027-01-11"],
            "shifts": {
                "day": 1,
                "night": 1
            },
            "rules": {}
        }

    def run_controller(self):
        controller = PlannerController(self.config)

        try:
            self.assertTrue(controller.start())

            controller.thread.join(timeout=60)

            self.assertFalse(controller.thread.is_alive())

            return controller.get_status()

        finally:
            controller.stop()

    def test_unlimited_mode(self):
        self.config["mode"] = "UNLIMITED"

        status = self.run_controller()

        self.assertEqual(status["count"], 2)
        self.assertEqual(status["state"], "FINISHED")
        self.assertEqual(status["finish_reason"], "COMPLETED")

    def test_limit_mode(self):
        self.config["mode"] = "LIMIT"
        self.config["limit"] = 1

        status = self.run_controller()

        self.assertEqual(status["count"], 1)
        self.assertEqual(status["state"], "FINISHED")
        self.assertEqual(status["finish_reason"], "LIMIT")

    def test_limit_more_than_available(self):
        self.config["mode"] = "LIMIT"
        self.config["limit"] = 10

        status = self.run_controller()

        self.assertEqual(status["count"], 2)
        self.assertEqual(status["state"], "FINISHED")
        self.assertEqual(status["finish_reason"], "COMPLETED")

    def test_timeout_without_results(self):
        self.config["mode"] = "TIMEOUT"
        self.config["timeout_seconds"] = 1

        with patch(
            "src.controller.generate_parallel_schedules",
            side_effect=wait_without_results
        ):
            status = self.run_controller()

        self.assertEqual(status["count"], 0)
        self.assertEqual(status["state"], "FINISHED")
        self.assertEqual(status["finish_reason"], "TIMEOUT")

    def test_timeout_during_pause(self):
        self.config["mode"] = "TIMEOUT"
        self.config["timeout_seconds"] = 2

        controller = PlannerController(self.config)

        with patch(
            "src.controller.generate_parallel_schedules",
            side_effect=wait_without_results
        ):
            try:
                self.assertTrue(controller.start())
                self.assertTrue(controller.pause())

                controller.thread.join(timeout=10)

                self.assertFalse(controller.thread.is_alive())

                status = controller.get_status()

                self.assertEqual(status["state"], "FINISHED")
                self.assertEqual(
                    status["finish_reason"], "TIMEOUT"
                )

            finally:
                controller.stop()


if __name__ == "__main__":
    unittest.main()