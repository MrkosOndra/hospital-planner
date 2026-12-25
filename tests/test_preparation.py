import unittest

from threading import Thread

from src.control import SearchControl
from src.scheduler import build_daily_options


class TestPreparation(unittest.TestCase):

    def setUp(self):
        self.config = {
            "doctors": [
                {"id": 1},
                {"id": 2}
            ],
            "days": ["Monday", "Tuesday"],
            "shifts": {"day": 1, "night": 1}
        }

    def start_paused_preparation(self):
        control = SearchControl()
        control.pause()

        results = []

        thread = Thread(
            target=lambda: results.append(
                build_daily_options(self.config, control)
            ),
            daemon=True
        )

        thread.start()

        self.addCleanup(self.cleanup_thread, control, thread)

        thread.join(timeout=0.2)

        self.assertTrue(thread.is_alive())
        self.assertEqual(results, [])

        return control, thread, results

    def cleanup_thread(self, control, thread):
        control.stop()
        thread.join(timeout=5)

    def test_stopped_preparation(self):
        control = SearchControl()
        control.stop()

        self.assertEqual(
            build_daily_options(self.config, control), []
        )

    def test_resume_preparation(self):
        control, thread, results = self.start_paused_preparation()

        control.resume()
        thread.join(timeout=5)

        self.assertFalse(thread.is_alive())

        expected = build_daily_options(self.config)

        self.assertEqual(results, [expected])

    def test_stop_paused_preparation(self):
        control, thread, results = self.start_paused_preparation()

        control.stop()
        thread.join(timeout=5)

        self.assertFalse(thread.is_alive())
        self.assertEqual(results, [[]])


if __name__ == "__main__":
    unittest.main()
