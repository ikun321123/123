from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models import RetrievalSnapshot
from app.persistence.retrieval_snapshot_repository import InMemoryRetrievalSnapshotRepository


class TestRetrievalSnapshotRepository(unittest.TestCase):
    def test_repository_round_trips_full_snapshot(self) -> None:
        repo = InMemoryRetrievalSnapshotRepository()
        snapshot = RetrievalSnapshot(
            snapshot_id="snapshot_001",
            knowledge_version="2026-05-09.1",
            unit_count=1,
            unit_ids=["graph-bfs-vs-dfs-concept-v1"],
            matched_units=[{"unit_id": "graph-bfs-vs-dfs-concept-v1"}],
            affinity_buckets={"explanation": [{"unit_id": "graph-bfs-vs-dfs-concept-v1"}]},
        )
        repo.save(snapshot)

        loaded = repo.get("snapshot_001")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.snapshot_id, "snapshot_001")
        self.assertEqual(loaded.unit_ids, ["graph-bfs-vs-dfs-concept-v1"])

    def test_repository_returns_snapshot_copy(self) -> None:
        repo = InMemoryRetrievalSnapshotRepository()
        snapshot = RetrievalSnapshot(
            snapshot_id="snapshot_001",
            knowledge_version="2026-05-09.1",
            unit_count=1,
            unit_ids=["graph-bfs-vs-dfs-concept-v1"],
            matched_units=[{"unit_id": "graph-bfs-vs-dfs-concept-v1"}],
            affinity_buckets={"explanation": [{"unit_id": "graph-bfs-vs-dfs-concept-v1"}]},
        )
        repo.save(snapshot)

        loaded = repo.get("snapshot_001")
        assert loaded is not None
        loaded.unit_ids.append("mutated")

        loaded_again = repo.get("snapshot_001")
        self.assertEqual(loaded_again.unit_ids, ["graph-bfs-vs-dfs-concept-v1"])


if __name__ == "__main__":
    unittest.main()
