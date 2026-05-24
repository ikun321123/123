from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.persistence import InMemoryLearningEventRepository
from app.persistence.protocols import LearningEventRepositoryProtocol, RunRepositoryProtocol


class TestPersistenceProtocols(unittest.TestCase):
    def test_in_memory_learning_event_repository_is_explicitly_named(self) -> None:
        repo = InMemoryLearningEventRepository()
        self.assertIsInstance(repo, LearningEventRepositoryProtocol)

    def test_run_repository_protocol_is_runtime_checkable(self) -> None:
        from app.persistence.in_memory import InMemoryRunRepository

        self.assertIsInstance(InMemoryRunRepository(), RunRepositoryProtocol)


if __name__ == "__main__":
    unittest.main()
