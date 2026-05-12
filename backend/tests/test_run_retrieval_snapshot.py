from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models import RetrievalSnapshot
from app.domain.models.run import Run


class TestRunRetrievalSnapshot(unittest.TestCase):
    def test_run_can_store_retrieval_snapshot_details(self) -> None:
        snapshot = RetrievalSnapshot(
            snapshot_id="snapshot_001",
            knowledge_version="2026-05-09.1",
            unit_count=3,
            unit_ids=["u1", "u2", "u3"],
            matched_units=[
                {
                    "unit_id": "u1",
                    "version": "2026-05-09.1",
                    "reason": "topic_match",
                }
            ],
        )

        run = Run(
            run_id="run_001",
            current_stage="stage_1_foundation",
            retrieval_snapshot_summary=snapshot,
        )

        data = run.to_dict()

        self.assertEqual(data["retrieval_snapshot_summary"]["unit_count"], 3)
        self.assertEqual(data["retrieval_snapshot_summary"]["unit_ids"], ["u1", "u2", "u3"])
        self.assertEqual(data["retrieval_snapshot_summary"]["matched_units"][0]["unit_id"], "u1")


if __name__ == "__main__":
    unittest.main()
