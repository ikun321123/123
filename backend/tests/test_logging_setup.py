from __future__ import annotations

import logging
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import configure_llm_debug_logging


class TestLoggingSetup(unittest.TestCase):
    def test_configure_llm_debug_logging_adds_file_handler_once(self) -> None:
        temp_dir = Path(tempfile.mkdtemp(prefix="llm-debug-log-test-"))
        log_path = temp_dir / "llm-debug.log"
        logger = logging.getLogger("app.integrations.llm_generation_client")
        original_handlers = list(logger.handlers)
        logger.handlers = []
        logger.propagate = False

        try:
            configure_llm_debug_logging(log_path)
            configure_llm_debug_logging(log_path)

            file_handlers = [handler for handler in logger.handlers if isinstance(handler, logging.FileHandler)]
            self.assertEqual(len(file_handlers), 1)
            self.assertTrue(log_path.exists())
        finally:
            for handler in logger.handlers:
                handler.close()
            logger.handlers = original_handlers
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
