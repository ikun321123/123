from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.api.runs_controller import list_runs
from app.api.schemas import RunListResponse


class _StubRunListReader:
    def __init__(self, runs: list[dict[str, object]]) -> None:
        self._runs = runs

    async def list_runs(self) -> list[dict[str, object]]:
        return list(self._runs)


class TestRunsController(unittest.TestCase):
    def test_list_runs_returns_serialized_runs_sorted_by_recent_activity(self) -> None:
        response = asyncio.run(
            list_runs(
                reader=_StubRunListReader(
                    [
                        {
                            "run_id": "run_old_001",
                            "status": "completed",
                            "current_stage": "stage_3_output",
                            "created_at": "2026-05-20T10:00:00Z",
                            "updated_at": "2026-05-20T10:05:00Z",
                        },
                        {
                            "run_id": "run_new_001",
                            "status": "streaming",
                            "current_stage": "stage_2_cards",
                            "created_at": "2026-05-21T10:00:00Z",
                            "updated_at": "2026-05-21T10:10:00Z",
                        },
                    ]
                )
            )
        )

        self.assertIsInstance(response, RunListResponse)
        self.assertEqual([run.run_id for run in response.runs], ["run_new_001", "run_old_001"])

    def test_list_runs_returns_empty_collection(self) -> None:
        response = asyncio.run(list_runs(reader=_StubRunListReader([])))
        self.assertEqual(response.runs, [])


if __name__ == "__main__":
    unittest.main()
