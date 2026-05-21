from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import HTTPException

from app.api.runs_controller import list_run_tasks
from app.api.schemas import RunTasksListResponse


class _StubRunTasksReader:
    def __init__(self, tasks_by_run_id: dict[str, list[dict[str, object]]]) -> None:
        self._tasks_by_run_id = tasks_by_run_id

    async def get_run_tasks(self, run_id: str) -> list[dict[str, object]] | None:
        return self._tasks_by_run_id.get(run_id)


class TestRunTasksController(unittest.TestCase):
    def test_list_run_tasks_returns_serialized_tasks(self) -> None:
        response = asyncio.run(
            list_run_tasks(
                "run_debug_001",
                reader=_StubRunTasksReader(
                    {
                        "run_debug_001": [
                            {
                                "task_id": "task_plan_run_debug_001_1",
                                "run_id": "run_debug_001",
                                "task_type": "planning_task",
                                "stage_id": "stage_1_foundation",
                                "target_card_type": None,
                                "generation_revision": 1,
                                "snapshot_id": "snapshot:run_debug_001:1",
                                "status": "succeeded",
                                "attempt": 1,
                                "max_attempts": 1,
                                "depends_on": ["task_snapshot_run_debug_001_1"],
                                "payload": {},
                                "result": {"learning_path": {"path_title": "Plan"}},
                                "error": None,
                                "created_at": "2026-05-21T10:19:41.000000Z",
                                "updated_at": "2026-05-21T10:19:42.000000Z",
                            }
                        ]
                    }
                ),
            )
        )

        self.assertIsInstance(response, RunTasksListResponse)
        self.assertEqual(response.run_id, "run_debug_001")
        self.assertEqual(len(response.tasks), 1)
        self.assertEqual(response.tasks[0].task_id, "task_plan_run_debug_001_1")
        self.assertEqual(response.tasks[0].status, "succeeded")

    def test_list_run_tasks_returns_404_when_run_not_found(self) -> None:
        with self.assertRaises(HTTPException) as context:
            asyncio.run(
                list_run_tasks(
                    "run_missing_001",
                    reader=_StubRunTasksReader({}),
                )
            )

        self.assertEqual(context.exception.status_code, 404)
        self.assertIn("run_missing_001", context.exception.detail)


if __name__ == "__main__":
    unittest.main()
