from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models.task import QueueTask
from app.persistence.task_repository import SqliteTaskRepository


class TestSqliteTaskRepository(unittest.TestCase):
    def test_find_duplicate_treats_none_target_card_type_as_same_slot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = SqliteTaskRepository(Path(tmp) / "app.db")
            repo.save(
                QueueTask(
                    task_id="task_1",
                    run_id="run_1",
                    task_type="planning_task",
                    stage_id="stage_1_foundation",
                    target_card_type=None,
                    generation_revision=1,
                    snapshot_id="snapshot_a",
                    status="queued",
                    attempt=0,
                    max_attempts=2,
                    depends_on=[],
                    payload={},
                    result=None,
                    error=None,
                    created_at="t1",
                    updated_at="t1",
                )
            )

            duplicate = repo.find_duplicate(
                run_id="run_1",
                generation_revision=1,
                stage_id="stage_1_foundation",
                task_type="planning_task",
                target_card_type=None,
            )

        self.assertIsNotNone(duplicate)
        assert duplicate is not None
        self.assertEqual(duplicate.task_id, "task_1")

    def test_get_returns_copy_not_live_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = SqliteTaskRepository(Path(tmp) / "app.db")
            repo.save(
                QueueTask(
                    task_id="task_1",
                    run_id="run_1",
                    task_type="planning_task",
                    stage_id="stage_1_foundation",
                    target_card_type=None,
                    generation_revision=1,
                    snapshot_id="snapshot_a",
                    status="queued",
                    attempt=0,
                    max_attempts=2,
                    depends_on=[],
                    payload={"topic": "trees"},
                    result=None,
                    error=None,
                    created_at="t1",
                    updated_at="t1",
                )
            )

            loaded = repo.get("task_1")
            assert loaded is not None
            loaded.payload["topic"] = "mutated"
            loaded_again = repo.get("task_1")

        self.assertIsNotNone(loaded_again)
        assert loaded_again is not None
        self.assertEqual(loaded_again.payload["topic"], "trees")

    def test_list_runnable_tasks_filters_by_dependency_and_revision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = SqliteTaskRepository(Path(tmp) / "app.db")
            repo.save(
                QueueTask(
                    task_id="snapshot_1",
                    run_id="run_1",
                    task_type="freeze_snapshot_task",
                    stage_id="stage_1_foundation",
                    target_card_type=None,
                    generation_revision=1,
                    snapshot_id="snapshot_a",
                    status="succeeded",
                    attempt=1,
                    max_attempts=1,
                    depends_on=[],
                    payload={},
                    result={"snapshot_id": "snapshot_a"},
                    error=None,
                    created_at="t1",
                    updated_at="t1",
                )
            )
            repo.save(
                QueueTask(
                    task_id="plan_1",
                    run_id="run_1",
                    task_type="planning_task",
                    stage_id="stage_1_foundation",
                    target_card_type=None,
                    generation_revision=1,
                    snapshot_id="snapshot_a",
                    status="queued",
                    attempt=0,
                    max_attempts=2,
                    depends_on=["snapshot_1"],
                    payload={},
                    result=None,
                    error=None,
                    created_at="t2",
                    updated_at="t2",
                )
            )

            runnable = repo.list_runnable_tasks(limit=10)

        self.assertEqual([task.task_id for task in runnable], ["plan_1"])


if __name__ == "__main__":
    unittest.main()
