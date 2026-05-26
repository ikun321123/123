from __future__ import annotations

import asyncio
import sys
import tempfile
import unittest
from contextlib import AbstractAsyncContextManager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.run_recovery_service import RunRecoveryService
from app.dependencies import DependencyContainer
from app.domain.models.run import Run
from app.domain.models.task import QueueTask
from app.domain import create_learner_profile
from app.main import create_app
from app.persistence.sqlite_run_repository import SqliteRunRepository
from app.persistence.task_repository import SqliteTaskRepository


class _RecoverySpy:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def create_run_creation_handler(self):
        return None

    def create_run_list_reader(self):
        return None

    def create_run_snapshot_reader(self):
        return None

    def create_run_events_reader(self):
        return None

    def create_run_tasks_reader(self):
        return None

    def create_student_profile_reader(self):
        return None

    def create_assessment_reader(self):
        return None

    def create_practice_attempt_handler(self):
        return None

    def create_resource_feedback_handler(self):
        return None

    def create_run_cancellation_handler(self):
        return None

    def create_run_card_regeneration_handler(self):
        return None

    def create_run_followup_handler(self):
        return None

    def create_run_event_stream(self):
        return None

    async def startup(self) -> None:
        self.calls.append("startup")


class TestAppStartupRecovery(unittest.TestCase):
    def test_lifespan_triggers_recovery_but_app_creation_does_not(self) -> None:
        import app.main as main_module

        original_container = main_module.container
        recovery_spy = _RecoverySpy()
        main_module.container = recovery_spy  # type: ignore[assignment]
        try:
            app = create_app()
            self.assertEqual(recovery_spy.calls, [])
            self.assertEqual(app.router.on_startup, [])

            lifespan_context = app.router.lifespan_context(app)
            self.assertIsInstance(lifespan_context, AbstractAsyncContextManager)

            async def _run_lifespan() -> None:
                async with lifespan_context:
                    return None

            import asyncio

            asyncio.run(_run_lifespan())
        finally:
            main_module.container = original_container

        self.assertEqual(recovery_spy.calls, ["startup"])

    def test_sqlite_startup_recovery_preserves_student_profiles_across_container_recreation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "app.db"
            first = DependencyContainer(storage_mode="sqlite", sqlite_path=db_path)
            seeded_profile = create_learner_profile(
                major_background="Computer Science",
                learning_goal="final-exam",
                weak_topics=["graphs"],
                resource_preference=["explanation"],
                time_budget="7_days",
            )
            first.student_profile_repository.upsert(
                student_id="student_recovery_001",
                learner_profile=seeded_profile,
                source="seed",
            )

            asyncio.run(first.startup())

            second = DependencyContainer(storage_mode="sqlite", sqlite_path=db_path)
            asyncio.run(second.startup())
            stored_profile = second.student_profile_repository.get("student_recovery_001")

            self.assertIsNotNone(stored_profile)
            assert stored_profile is not None
            self.assertEqual(stored_profile["latest_profile"], seeded_profile)
            self.assertEqual(len(stored_profile["profile_history"]), 1)
            self.assertEqual(stored_profile["profile_history"][0]["source"], "seed")

    def test_sqlite_startup_recovery_keeps_resumable_runs_and_profiles_together(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "app.db"
            run_repository = SqliteRunRepository(db_path)
            task_repository = SqliteTaskRepository(db_path)
            run_repository.save(
                Run(
                    run_id="run_recovery_001",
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
                    task_id="task_recovery_001",
                    run_id="run_recovery_001",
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

            first = DependencyContainer(storage_mode="sqlite", sqlite_path=db_path)
            first.student_profile_repository.upsert(
                student_id="student_recovery_002",
                learner_profile=create_learner_profile(
                    major_background="Computer Science",
                    learning_goal="final-exam",
                    weak_topics=["graphs"],
                    resource_preference=["explanation"],
                    time_budget="7_days",
                ),
                source="seed",
            )

            summary = RunRecoveryService(
                run_repository=first.run_repository,
                task_repository=first.task_repository,
            ).recover()
            self.assertEqual(summary.resumable_run_ids, ["run_recovery_001"])

            second = DependencyContainer(storage_mode="sqlite", sqlite_path=db_path)
            asyncio.run(second.startup())

            repaired_task = second.task_repository.get("task_recovery_001")
            resumed_run = second.run_repository.get_by_run_id("run_recovery_001")
            stored_profile = second.student_profile_repository.get("student_recovery_002")

            self.assertIsNotNone(repaired_task)
            assert repaired_task is not None
            self.assertNotEqual(repaired_task.status, "running")
            self.assertIsNotNone(resumed_run)
            assert resumed_run is not None
            self.assertNotEqual(resumed_run["status"], "pending")
            self.assertIsNotNone(stored_profile)
            assert stored_profile is not None
            self.assertEqual(stored_profile["profile_history"][0]["source"], "seed")


if __name__ == "__main__":
    unittest.main()
