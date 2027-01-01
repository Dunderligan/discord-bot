import io
import logging
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import support  # noqa: F401 - ensures src is on sys.path

import logging_config
from logging_config import configure_logging


class LoggingTest(unittest.TestCase):
    def setUp(self):
        root = logging.getLogger()
        self.original_handlers = root.handlers[:]
        self.original_level = root.level

        def restore():
            for handler in root.handlers[:]:
                root.removeHandler(handler)
                handler.close()
            for handler in self.original_handlers:
                root.addHandler(handler)
            root.setLevel(self.original_level)

        self.addCleanup(restore)

    def test_configure_logging_to_console_and_rotating_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "logs" / "bot.log"
            stream = io.StringIO()
            with patch("sys.stdout", stream):
                configure_logging("DEBUG", str(path))
                logging.getLogger("test").debug("hello %s", "world")
            for handler in logging.getLogger().handlers:
                handler.flush()
            self.assertIn("DEBUG [test] hello world", stream.getvalue())
            self.assertIn("DEBUG [test] hello world", path.read_text(encoding="utf-8"))

    def test_rejects_unknown_log_level(self):
        with self.assertRaises(ValueError):
            configure_logging("NOT_A_LEVEL")


if __name__ == "__main__":
    unittest.main()
