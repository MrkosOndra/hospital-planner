import unittest
import multiprocessing
from queue import Empty

from src.control import SearchControl
from src.worker import run_worker
from src.scheduler import build_daily_options


class TestControl(unittest.TestCase):

    def setUp(self):
        self.config = {
            "doctors": [
                {"id": 1},
                {"id": 2}
            ],
            "days": ["Monday", "Tuesday"],
            "shifts": {"day": 1, "night": 1}
        }

    def start_worker(self):
        context = multiprocessing.get_context("spawn")

        control = SearchControl()
        control.pause()

        options = build_daily_options(self.config)
        result_queue = context.Queue()

        process = context.Process(
            target=run_worker,
            args=(
                1,
                self.config,
                options,
                options[0],
                result_queue,
                control
            )
        )

        process.start()

        self.addCleanup(
            self.cleanup_worker, process, result_queue, control
        )

        message = result_queue.get(timeout=10)

        self.assertEqual(message[0], "started")

        return control, result_queue, process

    def cleanup_worker(self, process, result_queue, control):
        control.stop()

        process.join(timeout=3)

        if process.is_alive():
            process.terminate()
            process.join()

        result_queue.close()
        result_queue.join_thread()

    def test_initial_state(self):
        control = SearchControl()

        self.assertTrue(control.checkpoint())
        self.assertFalse(control.is_stopped())

    def test_stop(self):
        control = SearchControl()
        control.stop()

        self.assertTrue(control.is_stopped())
        self.assertFalse(control.checkpoint())
    def test_pause_and_resume(self):
        control, result_queue, process = self.start_worker()

        message = result_queue.get(timeout=10)
        self.assertEqual(message[0], "paused")

        with self.assertRaises(Empty):
            result_queue.get(timeout=0.2)

        control.resume()

        message = result_queue.get(timeout=10)
        self.assertEqual(message[0], "resumed")

        for _ in range(4):
            message = result_queue.get(timeout=10)
            self.assertEqual(message[0], "result")

        message = result_queue.get(timeout=10)
        self.assertEqual(message[0], "done")

        process.join(timeout=10)
        self.assertEqual(process.exitcode, 0)


    def test_stop_while_paused(self):
        control, result_queue, process = self.start_worker()

        message = result_queue.get(timeout=10)
        self.assertEqual(message[0], "paused")

        control.stop()

        message = result_queue.get(timeout=10)
        self.assertEqual(message[0], "done")

        process.join(timeout=10)
        self.assertEqual(process.exitcode, 0)

if __name__ == "__main__":
    unittest.main()