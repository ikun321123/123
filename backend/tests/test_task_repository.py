from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models.task import QueueTask
from app.persistence.task_repository import InMemoryTaskRepository, build_task_dedupe_key


class TestTaskRepository(unittest.TestCase):
    def test_build_task_dedupe_key_normalizes_none_target_card_type(self) -> None:
        self.assertEqual(
            build_task_dedupe_key(
                run_id="run_1",
                generation_revision=1,
                stage_id="stage_1_foundation",
                task_type="planning_task",
                target_card_type=None,
            ),
            "run_1:1:stage_1_foundation:planning_task:__none__",
        )

    def test_list_runnable_tasks_filters_by_dependency_and_revision(self) -> None:
        repo = InMemoryTaskRepository()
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
                created_at="t1",
                updated_at="t1",
            )
        )

        runnable = repo.list_runnable_tasks(limit=10)
        self.assertEqual([task.task_id for task in runnable], ["plan_1"])

    def test_find_duplicate_returns_matching_task(self) -> None:
        repo = InMemoryTaskRepository()
        task = QueueTask(
            task_id="task_1",
            run_id="run_1",
            task_type="generate_card_task",
            stage_id="stage_2_deepen",
            target_card_type="practice_set",
            generation_revision=2,
            snapshot_id="snapshot_b",
            status="queued",
            attempt=0,
            max_attempts=2,
            depends_on=[],
            payload={"topic": "graphs"},
            result=None,
            error=None,
            created_at="t1",
            updated_at="t1",
        )

        repo.save(task)

        duplicate = repo.find_duplicate(
            run_id="run_1",
            generation_revision=2,
            stage_id="stage_2_deepen",
            task_type="generate_card_task",
            target_card_type="practice_set",
        )

        self.assertIsNotNone(duplicate)
        self.assertEqual(duplicate.task_id, "task_1")

    def test_resave_removes_stale_dedupe_key(self) -> None:
        repo = InMemoryTaskRepository()
        repo.save(
            QueueTask(
                task_id="task_1",
                run_id="run_1",
                task_type="generate_card_task",
                stage_id="stage_2_deepen",
                target_card_type="practice_set",
                generation_revision=2,
                snapshot_id="snapshot_b",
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
        repo.save(
            QueueTask(
                task_id="task_1",
                run_id="run_1",
                task_type="generate_card_task",
                stage_id="stage_2_deepen",
                target_card_type="practice_set",
                generation_revision=3,
                snapshot_id="snapshot_c",
                status="queued",
                attempt=0,
                max_attempts=2,
                depends_on=[],
                payload={},
                result=None,
                error=None,
                created_at="t2",
                updated_at="t2",
            )
        )

        old_duplicate = repo.find_duplicate(
            run_id="run_1",
            generation_revision=2,
            stage_id="stage_2_deepen",
            task_type="generate_card_task",
            target_card_type="practice_set",
        )
        new_duplicate = repo.find_duplicate(
            run_id="run_1",
            generation_revision=3,
            stage_id="stage_2_deepen",
            task_type="generate_card_task",
            target_card_type="practice_set",
        )

        self.assertIsNone(old_duplicate)
        self.assertIsNotNone(new_duplicate)
        self.assertEqual(new_duplicate.task_id, "task_1")

    def test_list_runnable_tasks_excludes_missing_dependency(self) -> None:
        repo = InMemoryTaskRepository()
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
                depends_on=["missing_task"],
                payload={},
                result=None,
                error=None,
                created_at="t1",
                updated_at="t1",
            )
        )

        runnable = repo.list_runnable_tasks(limit=10)
        self.assertEqual(runnable, [])

    def test_from_mapping_rejects_unknown_status(self) -> None:
        with self.assertRaises(ValueError):
            QueueTask.from_mapping(
                {
                    "task_id": "task_1",
                    "run_id": "run_1",
                    "task_type": "planning_task",
                    "stage_id": "stage_1_foundation",
                    "target_card_type": None,
                    "generation_revision": 1,
                    "snapshot_id": "snapshot_a",
                    "status": "mystery_status",
                }
            )


if __name__ == "__main__":
    unittest.main()
