from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import DependencyContainer
from app.domain.models import Run
from app.domain.models.task import QueueTask
from app.orchestration.task_queue import TaskQueue
from app.persistence.in_memory import InMemoryRunRepository
from app.persistence.task_repository import InMemoryTaskRepository


class _FakeWorker:
    def __init__(self) -> None:
        self.active = 0
        self.max_active = 0
        self.started: list[str] = []
        self.completed: list[str] = []
        self.writebacks: list[tuple[str, str]] = []
        self._events: dict[str, asyncio.Event] = {}
        self._finish_order: list[str] = []
        self._attempts: dict[str, int] = {}

    async def execute(self, task: QueueTask) -> dict[str, object]:
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        self.started.append(task.task_id)
        try:
            event = self._events.get(task.task_id)
            if event is not None:
                await event.wait()

            self._attempts[task.task_id] = self._attempts.get(task.task_id, 0) + 1
            if task.payload.get("fail_once") and self._attempts[task.task_id] == 1:
                raise RuntimeError("retryable failure")

            self.completed.append(task.task_id)
            self._finish_order.append(task.task_id)
            return {
                "task_id": task.task_id,
                "task_type": task.task_type,
                "record_writeback": task.payload.get("record_writeback", True),
            }
        finally:
            self.active -= 1

    async def apply_result(self, task: QueueTask, result: dict[str, object]) -> bool:
        if result.get("record_writeback"):
            self.writebacks.append((task.task_id, task.run_id))
        return bool(result.get("record_writeback", True))

    def block(self, *task_ids: str) -> None:
        for task_id in task_ids:
            self._events[task_id] = asyncio.Event()

    def release(self, *task_ids: str) -> None:
        for task_id in task_ids:
            event = self._events.get(task_id)
            if event is not None:
                event.set()


def _make_run(
    run_id: str,
    *,
    generation_revision: int = 1,
    run_deadline_at: str | None = None,
    cancel_state: str = "active",
) -> Run:
    return Run(
        run_id=run_id,
        status="streaming",
        current_stage="stage_1_foundation",
        learner_profile={},
        learning_path={},
        cards_by_stage={},
        stage_slots={},
        sidebar_summary={},
        timeouts={},
        generation_revision=generation_revision,
        run_deadline_at=run_deadline_at,
        cancel_state=cancel_state,
        created_at="2026-05-19T00:00:00+00:00",
        updated_at="2026-05-19T00:00:00+00:00",
    )


def _make_task(
    task_id: str,
    run_id: str,
    *,
    task_type: str = "planning_task",
    generation_revision: int = 1,
    status: str = "queued",
    attempt: int = 0,
    max_attempts: int = 1,
    depends_on: list[str] | None = None,
    payload: dict[str, object] | None = None,
    created_at: str = "2026-05-19T00:00:00+00:00",
) -> QueueTask:
    return QueueTask(
        task_id=task_id,
        run_id=run_id,
        task_type=task_type,
        stage_id="stage_1_foundation",
        target_card_type=payload.get("target_card_type") if payload else None,
        generation_revision=generation_revision,
        snapshot_id="snapshot_a",
        status=status,
        attempt=attempt,
        max_attempts=max_attempts,
        depends_on=list(depends_on or []),
        payload=dict(payload or {}),
        result=None,
        error=None,
        created_at=created_at,
        updated_at=created_at,
    )


class TestTaskQueue(unittest.IsolatedAsyncioTestCase):
    async def test_process_wide_concurrency_budget_is_enforced(self) -> None:
        worker = _FakeWorker()
        worker.block("task_1", "task_2", "task_3")
        task_repository = InMemoryTaskRepository(
            [
                _make_task("task_1", "run_1", created_at="2026-05-19T00:00:01+00:00"),
                _make_task("task_2", "run_2", created_at="2026-05-19T00:00:02+00:00"),
                _make_task("task_3", "run_3", created_at="2026-05-19T00:00:03+00:00"),
            ]
        )
        run_repository = InMemoryRunRepository(
            [_make_run("run_1"), _make_run("run_2"), _make_run("run_3")]
        )
        queue = TaskQueue(
            task_repository=task_repository,
            run_repository=run_repository,
            worker=worker,
            max_concurrency=2,
        )

        drain = asyncio.create_task(queue.run_until_idle())
        await asyncio.sleep(0.05)

        self.assertEqual(worker.max_active, 2)
        self.assertEqual(set(worker.started), {"task_1", "task_2"})
        self.assertNotIn("task_3", worker.started)

        worker.release("task_1", "task_2", "task_3")
        await drain

        self.assertEqual(worker.completed, ["task_1", "task_2", "task_3"])

    async def test_per_run_fairness_uses_round_robin_dispatch(self) -> None:
        worker = _FakeWorker()
        task_repository = InMemoryTaskRepository(
            [
                _make_task("run1_a", "run_1", created_at="2026-05-19T00:00:01+00:00"),
                _make_task("run1_b", "run_1", created_at="2026-05-19T00:00:02+00:00"),
                _make_task("run2_a", "run_2", created_at="2026-05-19T00:00:03+00:00"),
                _make_task("run2_b", "run_2", created_at="2026-05-19T00:00:04+00:00"),
            ]
        )
        run_repository = InMemoryRunRepository([_make_run("run_1"), _make_run("run_2")])
        queue = TaskQueue(
            task_repository=task_repository,
            run_repository=run_repository,
            worker=worker,
            max_concurrency=1,
        )

        await queue.run_until_idle()

        self.assertEqual(worker.started, ["run1_a", "run2_a", "run1_b", "run2_b"])

    async def test_dependency_satisfaction_blocks_dispatch_until_parent_succeeds(self) -> None:
        worker = _FakeWorker()
        worker.block("snapshot_1")
        task_repository = InMemoryTaskRepository(
            [
                _make_task("snapshot_1", "run_1", task_type="freeze_snapshot_task"),
                _make_task(
                    "plan_1",
                    "run_1",
                    task_type="planning_task",
                    depends_on=["snapshot_1"],
                    created_at="2026-05-19T00:00:01+00:00",
                ),
            ]
        )
        run_repository = InMemoryRunRepository([_make_run("run_1")])
        queue = TaskQueue(
            task_repository=task_repository,
            run_repository=run_repository,
            worker=worker,
            max_concurrency=2,
        )

        drain = asyncio.create_task(queue.run_until_idle())
        await asyncio.sleep(0.05)
        self.assertEqual(worker.started, ["snapshot_1"])

        worker.release("snapshot_1")
        await drain

        self.assertEqual(worker.started, ["snapshot_1", "plan_1"])
        self.assertEqual(task_repository.get("plan_1").status, "succeeded")

    async def test_cancellation_propagates_to_queued_and_running_tasks(self) -> None:
        worker = _FakeWorker()
        worker.block("task_running")
        task_repository = InMemoryTaskRepository(
            [
                _make_task("task_running", "run_1", created_at="2026-05-19T00:00:01+00:00"),
                _make_task("task_queued", "run_1", created_at="2026-05-19T00:00:02+00:00"),
            ]
        )
        run_repository = InMemoryRunRepository([_make_run("run_1")])
        queue = TaskQueue(
            task_repository=task_repository,
            run_repository=run_repository,
            worker=worker,
            max_concurrency=1,
        )

        drain = asyncio.create_task(queue.run_until_idle())
        await asyncio.sleep(0.05)
        await queue.cancel_run("run_1")
        worker.release("task_running")
        await drain

        self.assertEqual(task_repository.get("task_queued").status, "cancelled")
        self.assertEqual(task_repository.get("task_running").status, "cancelled")
        self.assertEqual(worker.writebacks, [])

    async def test_deadline_refuses_new_retries(self) -> None:
        worker = _FakeWorker()
        task_repository = InMemoryTaskRepository(
            [
                _make_task(
                    "task_retry",
                    "run_1",
                    task_type="generate_core_card_task",
                    max_attempts=2,
                    payload={"fail_once": True},
                )
            ]
        )
        run_repository = InMemoryRunRepository(
            [_make_run("run_1", run_deadline_at="2026-05-19T00:00:00+00:00")]
        )
        queue = TaskQueue(
            task_repository=task_repository,
            run_repository=run_repository,
            worker=worker,
            max_concurrency=1,
        )

        await queue.run_until_idle()

        task = task_repository.get("task_retry")
        self.assertIsNotNone(task)
        assert task is not None
        self.assertEqual(task.status, "timed_out")
        self.assertEqual(task.attempt, 1)

    async def test_stale_revision_results_are_dropped(self) -> None:
        worker = _FakeWorker()
        worker.block("stale_task")
        task_repository = InMemoryTaskRepository(
            [
                _make_task(
                    "stale_task",
                    "run_1",
                    task_type="generate_core_card_task",
                    generation_revision=1,
                )
            ]
        )
        run_repository = InMemoryRunRepository([_make_run("run_1", generation_revision=1)])
        queue = TaskQueue(
            task_repository=task_repository,
            run_repository=run_repository,
            worker=worker,
            max_concurrency=1,
        )

        drain = asyncio.create_task(queue.run_until_idle())
        await asyncio.sleep(0.05)
        updated = run_repository.get_model_by_run_id("run_1")
        assert updated is not None
        updated.generation_revision = 2
        run_repository.save(updated)
        worker.release("stale_task")
        await drain

        task = task_repository.get("stale_task")
        self.assertIsNotNone(task)
        assert task is not None
        self.assertEqual(task.status, "cancelled")
        self.assertEqual(worker.writebacks, [])

    async def test_failed_dependency_marks_descendant_terminal_and_drain_finishes(self) -> None:
        worker = _FakeWorker()
        task_repository = InMemoryTaskRepository(
            [
                _make_task(
                    "core_failed",
                    "run_1",
                    task_type="generate_core_card_task",
                    status="failed",
                ),
                _make_task(
                    "quality_waiting",
                    "run_1",
                    task_type="quality_check_task",
                    depends_on=["core_failed"],
                    created_at="2026-05-19T00:00:01+00:00",
                ),
            ]
        )
        run_repository = InMemoryRunRepository([_make_run("run_1")])
        queue = TaskQueue(
            task_repository=task_repository,
            run_repository=run_repository,
            worker=worker,
            max_concurrency=1,
        )

        await asyncio.wait_for(queue.run_until_idle(), timeout=0.5)

        blocked_task = task_repository.get("quality_waiting")
        self.assertIsNotNone(blocked_task)
        assert blocked_task is not None
        self.assertEqual(blocked_task.status, "failed")
        self.assertEqual(worker.started, [])

    async def test_exhausted_queued_task_is_finalized_so_drain_can_finish(self) -> None:
        worker = _FakeWorker()
        task_repository = InMemoryTaskRepository(
            [
                _make_task(
                    "exhausted_task",
                    "run_1",
                    task_type="generate_core_card_task",
                    status="queued",
                    attempt=1,
                    max_attempts=1,
                ),
            ]
        )
        run_repository = InMemoryRunRepository([_make_run("run_1")])
        queue = TaskQueue(
            task_repository=task_repository,
            run_repository=run_repository,
            worker=worker,
            max_concurrency=1,
        )

        await asyncio.wait_for(queue.run_until_idle(), timeout=0.5)

        exhausted_task = task_repository.get("exhausted_task")
        self.assertIsNotNone(exhausted_task)
        assert exhausted_task is not None
        self.assertEqual(exhausted_task.status, "failed")
        self.assertEqual(worker.started, [])

    async def test_runtime_orchestrator_path_dispatches_through_task_queue(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        executed: list[str] = []
        original_execute = container.task_worker.execute

        async def recording_execute(task: QueueTask) -> dict[str, object]:
            executed.append(task.task_type)
            return await original_execute(task)

        container.task_worker.execute = recording_execute  # type: ignore[method-assign]
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="I need a study pack for trees and graphs.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "quiz", "code-demo", "learning-path"],
                course_scope=["tree", "graph"],
                idempotency_key="queue-runtime-001",
            )
        )

        await container.orchestrator.advance_run(result.run_id)

        run = container.run_repository.get_by_run_id(result.run_id)
        self.assertIsNotNone(run)
        assert run is not None
        self.assertEqual(run["status"], "completed")
        self.assertIn("freeze_snapshot_task", executed)
        self.assertIn("planning_task", executed)
        self.assertIn("quality_check_task", executed)
        self.assertTrue(any(task_type == "generate_core_card_task" for task_type in executed))
        self.assertTrue(any(task_type == "generate_extended_card_task" for task_type in executed))

    async def test_runtime_cancellation_adapter_marks_queue_tasks_cancelled(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        container.task_repository.save(
            _make_task(
                "queued_cancel_me",
                "run_cancel_1",
                task_type="planning_task",
            )
        )
        container.run_repository.save(_make_run("run_cancel_1"))

        response = await container.create_run_cancellation_handler().cancel_run("run_cancel_1")

        task = container.task_repository.get("queued_cancel_me")
        run = container.run_repository.get_by_run_id("run_cancel_1")
        self.assertIsNotNone(task)
        self.assertIsNotNone(run)
        assert task is not None
        assert run is not None
        self.assertEqual(response["status"], "cancelled")
        self.assertEqual(task.status, "cancelled")
        self.assertEqual(run["cancel_state"], "cancelled")

    async def test_resume_run_drains_existing_persisted_task_graph(self) -> None:
        worker = _FakeWorker()
        task_repository = InMemoryTaskRepository(
            [
                _make_task("resume_task", "run_1", created_at="2026-05-19T00:00:01+00:00"),
            ]
        )
        run_repository = InMemoryRunRepository([_make_run("run_1")])
        queue = TaskQueue(
            task_repository=task_repository,
            run_repository=run_repository,
            worker=worker,
            max_concurrency=1,
        )
        container = DependencyContainer(storage_mode="memory")
        orchestrator = container.orchestrator.__class__(
            run_repository,
            container.event_repository,
            task_queue=queue,
            task_repository=task_repository,
            retrieval_snapshot_repository=container.retrieval_snapshot_repository,
        )

        await orchestrator.resume_run("run_1")

        resumed = task_repository.get("resume_task")
        self.assertIsNotNone(resumed)
        assert resumed is not None
        self.assertEqual(resumed.status, "succeeded")
        self.assertEqual(worker.started, ["resume_task"])


if __name__ == "__main__":
    unittest.main()
