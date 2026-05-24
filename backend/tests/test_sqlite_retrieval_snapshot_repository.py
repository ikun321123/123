from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models import RetrievalSnapshot
from app.persistence.sqlite_retrieval_snapshot_repository import SqliteRetrievalSnapshotRepository


class TestSqliteRetrievalSnapshotRepository(unittest.TestCase):
    def test_repository_round_trips_full_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = SqliteRetrievalSnapshotRepository(Path(tmp) / "app.db")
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
        assert loaded is not None
        self.assertEqual(loaded.unit_ids, ["graph-bfs-vs-dfs-concept-v1"])


if __name__ == "__main__":
    unittest.main()
