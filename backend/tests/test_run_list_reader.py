from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.dependencies import RunListReaderAdapter
from app.persistence.in_memory import InMemoryRunRepository


class TestRunListReaderAdapter(unittest.TestCase):
    def test_list_runs_returns_all_runs_sorted_desc(self) -> None:
        repo = InMemoryRunRepository(
            seed_runs=[
                {
                    "run_id": "run_a",
                    "status": "completed",
                    "current_stage": "stage_3_output",
                    "created_at": "2026-05-20T10:00:00Z",
                    "updated_at": "2026-05-20T10:05:00Z",
                },
                {
                    "run_id": "run_b",
                    "status": "streaming",
                    "current_stage": "stage_2_cards",
                    "created_at": "2026-05-21T10:00:00Z",
                    "updated_at": "2026-05-21T10:10:00Z",
                },
            ]
        )

        reader = RunListReaderAdapter(repo)
        result = asyncio.run(reader.list_runs())

        self.assertEqual([run["run_id"] for run in result], ["run_b", "run_a"])


if __name__ == "__main__":
    unittest.main()
