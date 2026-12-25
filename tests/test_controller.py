import unittest

from src.controller import PlannerController


class TestController(unittest.TestCase):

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
            "days": ["Monday", "Tuesday"],
            "shifts": {"day": 1, "night": 1}
        }

        self.controller = PlannerController(self.config)

        self.addCleanup(self.controller.stop)

    def wait_for_finish(self):
        self.controller.thread.join(timeout=30)

        self.assertFalse(
            self.controller.thread.is_alive()
        )

        return self.controller.get_status()

    def test_initial_state(self):
        status = self.controller.get_status()

        self.assertEqual(status["state"], "IDLE")
        self.assertEqual(status["count"], 0)
        self.assertFalse(self.controller.pause())
        self.assertFalse(self.controller.resume())

    def test_successful_generation(self):
        self.assertTrue(self.controller.start())

        status = self.wait_for_finish()

        self.assertEqual(status["state"], "FINISHED")
        self.assertEqual(status["count"], 4)
        self.assertEqual(status["best_score"], 4)

    def test_worker_statistics(self):
        self.assertTrue(self.controller.start())

        status = self.wait_for_finish()

        workers = status["workers"]

        self.assertEqual(len(workers), 2)

        total = sum(
            worker["count"] for worker in workers.values()
        )

        self.assertEqual(total, status["count"])

        pids = {
            worker["pid"] for worker in workers.values()
        }

        self.assertEqual(len(pids), 2)

        for worker in workers.values():
            self.assertEqual(worker["state"], "DONE")

    def test_restart(self):
        self.assertTrue(self.controller.start())
        self.wait_for_finish()

        self.assertTrue(self.controller.restart())

        status = self.wait_for_finish()

        self.assertEqual(status["state"], "FINISHED")
        self.assertEqual(status["count"], 4)

    def test_error_handling(self):
        self.config["processes"] = 0

        self.assertTrue(self.controller.start())

        status = self.wait_for_finish()

        self.assertEqual(status["state"], "ERROR")
        self.assertIsNotNone(status["error"])


if __name__ == "__main__":
    unittest.main()