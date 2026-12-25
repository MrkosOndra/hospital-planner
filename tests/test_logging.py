import unittest

from tempfile import TemporaryDirectory

from src.logging_utils import create_logger, close_logger
from src.controller import PlannerController


class TestLogging(unittest.TestCase):

    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

        self.logger, self.path = create_logger(
            self.directory.name
        )

        self.addCleanup(close_logger, self.logger)

    def test_log_file_creation(self):
        self.logger.info("Test message")

        content = self.path.read_text(encoding="utf-8")

        self.assertIn("Test message", content)
        self.assertIn("INFO", content)

    def test_unique_log_files(self):
        logger, path = create_logger(self.directory.name)

        self.addCleanup(close_logger, logger)

        self.assertNotEqual(self.path, path)

    def test_controller_logging(self):
        config = {
            "processes": 2,
            "doctors": [
                {"id": 1},
                {"id": 2}
            ],
            "days": ["Monday", "Tuesday"],
            "shifts": {"day": 1, "night": 1}
        }

        controller = PlannerController(config, self.logger)

        self.addCleanup(controller.stop)

        self.assertTrue(controller.start())

        controller.thread.join(timeout=30)

        self.assertFalse(controller.thread.is_alive())

        content = self.path.read_text(encoding="utf-8")

        self.assertIn("Generation started", content)
        self.assertIn("Worker 1 started", content)
        self.assertIn("Worker 2 started", content)
        self.assertIn(
            "Generation ended: state=FINISHED, results=4",
            content
        )

    def test_error_logging(self):
        controller = PlannerController(
            {"processes": 0}, self.logger
        )

        self.addCleanup(controller.stop)

        self.assertTrue(controller.start())

        controller.thread.join(timeout=30)

        self.assertFalse(controller.thread.is_alive())

        content = self.path.read_text(encoding="utf-8")

        self.assertIn("ERROR", content)
        self.assertIn("Generation failed", content)


if __name__ == "__main__":
    unittest.main()