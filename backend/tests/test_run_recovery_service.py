from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.run_recovery_service import RunRecoveryService
from app.domain.models.run import Run
from app.domain.models.task import QueueTask
from app.persistence.sqlite_run_repository import SqliteRunRepository
from app.persistence.task_repository import SqliteTaskRepository


class TestRunRecoveryService(unittest.TestCase):
    def test_recovery_moves_running_tasks_back_to_queued_and_returns_run_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "app.db"
            run_repository = SqliteRunRepository(db_path)
            task_repository = SqliteTaskRepository(db_path)
            run_repository.save(
                Run(
                    run_id="run_1",
                    status="streaming",
                    current_stage="stage_1_foundation",
                    generation_revision=1,
                    learner_profile={},
                    learning_path={},
                    cards_by_stage={},
                    stage_slots={},
                    sidebar_summary={},
                    timeouts={},
                    cancel_state="active",
                    created_at="2026-05-24T00:00:00+00:00",
                    updated_at="2026-05-24T00:00:00+00:00",
                )
            )
            task_repository.save(
                QueueTask(
                    task_id="task_1",
                    run_id="run_1",
                    task_type="planning_task",
                    stage_id="stage_1_foundation",
                    target_card_type=None,
                    generation_revision=1,
                    snapshot_id="snapshot_a",
                    status="running",
                    attempt=1,
                    max_attempts=2,
                    depends_on=[],
                    payload={},
                    result=None,
                    error=None,
                    created_at="2026-05-24T00:00:00+00:00",
                    updated_at="2026-05-24T00:00:00+00:00",
                )
            )

            service = RunRecoveryService(
                run_repository=run_repository,
                task_repository=task_repository,
            )

            summary = service.recover()
            repaired = task_repository.get("task_1")

        self.assertEqual(summary.resumable_run_ids, ["run_1"])
        self.assertIsNotNone(repaired)
        assert repaired is not None
        self.assertEqual(repaired.status, "queued")


if __name__ == "__main__":
    unittest.main()
