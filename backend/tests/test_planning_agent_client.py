from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models import RetrievalSnapshot
from app.integrations.planning_agent_client import PlanningAgentClient


class TestPlanningAgentClient(unittest.TestCase):
    def test_planning_agent_builds_learning_path_from_profile_and_snapshot(self) -> None:
        client = PlanningAgentClient()
        snapshot = RetrievalSnapshot(
            snapshot_id="snapshot_001",
            knowledge_version="2026-05-09.1",
            unit_count=2,
            unit_ids=["tree-preorder-traversal-concept-v1", "graph-bfs-vs-dfs-concept-v1"],
            matched_units=[],
            affinity_buckets={},
        )

        learning_path = client.build_learning_path(
            learner_profile={
                "weak_topics": ["tree", "graph"],
                "goal_type": "final-exam",
            },
            snapshot=snapshot,
            current_stage="stage_1_foundation",
        )

        self.assertIn("tree", learning_path["path_title"].lower())
        self.assertIn("graph", learning_path["path_title"].lower())
        self.assertEqual(learning_path["stages"][0]["stage_id"], "stage_1_foundation")
        self.assertTrue(learning_path["estimated_total_time"])


if __name__ == "__main__":
    unittest.main()
