from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.integrations.retrieval_client import RetrievalClient


class TestRetrievalClient(unittest.TestCase):
    def test_retrieval_client_returns_matching_units_for_tree_scope(self) -> None:
        client = RetrievalClient()

        snapshot = client.freeze_snapshot(
            weak_topics=["tree"],
            preferred_resource_style=["explanation", "code-demo"],
        )

        self.assertGreater(snapshot.unit_count, 0)
        self.assertTrue(any("tree" in unit["unit_id"] for unit in snapshot.matched_units))
        self.assertEqual(snapshot.knowledge_version, "2026-05-09.1")

    def test_retrieval_client_groups_units_by_resource_affinity(self) -> None:
        client = RetrievalClient()

        snapshot = client.freeze_snapshot(
            weak_topics=["tree"],
            preferred_resource_style=["explanation", "code-demo"],
        )

        snapshot_dict = snapshot.to_dict()

        self.assertIn("affinity_buckets", snapshot_dict)
        self.assertIn("explanation", snapshot_dict["affinity_buckets"])
        self.assertIn("code-demo", snapshot_dict["affinity_buckets"])
        self.assertTrue(snapshot_dict["affinity_buckets"]["explanation"])
        self.assertTrue(snapshot_dict["affinity_buckets"]["code-demo"])


if __name__ == "__main__":
    unittest.main()
