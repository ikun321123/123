from __future__ import annotations

import asyncio
import unittest
from datetime import datetime, timezone

from app.api.schemas import FollowupRunRequest
from app.dependencies import DependencyContainer, RunFollowupHandlerAdapter
from app.domain.models.run import Run
from app.orchestration.demo_orchestrator import DemoRunOrchestrator
from app.persistence.in_memory import InMemoryEventRepository, InMemoryRunRepository
from pydantic import ValidationError

UTC = timezone.utc


class TestTutorFollowupSchema(unittest.TestCase):
    def test_followup_request_defaults_to_run_revision_mode(self) -> None:
        payload = FollowupRunRequest.model_validate({"message": "Rebuild this stage."})
        self.assertEqual(payload.mode, "run_revision")

    def test_followup_request_accepts_tutor_question_mode(self) -> None:
        payload = FollowupRunRequest.model_validate(
            {"message": "Why is BFS level-order like this?", "mode": "tutor_question"}
        )
        self.assertEqual(payload.mode, "tutor_question")

    def test_followup_request_rejects_invalid_mode(self) -> None:
        with self.assertRaises(ValidationError):
            FollowupRunRequest.model_validate(
                {"message": "Why is BFS level-order like this?", "mode": "freeform_chat"}
            )

    def test_tutor_answer_payload_schema_accepts_task_three_fields(self) -> None:
        from app.api.schemas import RunEventResponse, TutorAnswerPayload

        payload = TutorAnswerPayload.model_validate(
            {
                "message": "Tutor answer placeholder: Why is DFS path-first?",
                "question": "Why is DFS path-first?",
                "current_stage": "stage_001",
                "triggered_cards": ["practice_set"],
            }
        )

        self.assertEqual(payload.current_stage, "stage_001")
        self.assertEqual(payload.triggered_cards, ["practice_set"])
        event = RunEventResponse.model_validate(
            {
                "event_id": "evt_tutor_001",
                "event_type": "tutor_answer_ready",
                "stage": "tutor_stage",
                "payload": payload.model_dump(),
                "created_at": "2026-05-22T00:00:00Z",
            }
        )
        self.assertEqual(event.payload.question, "Why is DFS path-first?")


class _BlockingTutorOrchestrator:
    def __init__(self) -> None:
        self.revision_calls: list[tuple[str, str]] = []
        self.tutor_calls: list[tuple[str, str]] = []
        self._entered = asyncio.Event()
        self._release = asyncio.Event()

    async def regenerate_stage_from_followup(self, run_id: str, *, message: str) -> None:
        self.revision_calls.append((run_id, message))

    async def answer_tutor_question(self, run_id: str, *, message: str) -> None:
        self.tutor_calls.append((run_id, message))
        self._entered.set()
        await self._release.wait()

    async def wait_until_entered(self) -> None:
        await self._entered.wait()

    def release(self) -> None:
        self._release.set()


class TestTutorFollowupHandler(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.run_repository = InMemoryRunRepository()
        self.event_repository = InMemoryEventRepository()
        self.orchestrator = _BlockingTutorOrchestrator()
        self.handler = RunFollowupHandlerAdapter(
            self.run_repository,
            self.event_repository,
            self.orchestrator,
        )
        created_at = datetime.now(UTC).isoformat()
        self.run = Run(
            run_id="run_tutor_001",
            status="completed",
            current_stage="stage_001",
            generation_revision=4,
            sidebar_summary={
                "input_summary": "Existing learner summary",
                "generation_revision": 4,
            },
            created_at=created_at,
            updated_at=created_at,
        )
        self.run_repository.save(self.run)

    async def _wait_for_tutor_idle(self) -> dict[str, object]:
        for _ in range(20):
            updated_run = self.run_repository.get_by_run_id(self.run.run_id)
            if updated_run is not None and not updated_run["tutor_state"]["in_flight"]:
                return updated_run
            await asyncio.sleep(0)
        self.fail("Tutor state did not return to idle in time")

    async def test_submit_followup_routes_tutor_mode_without_overwriting_revision_state(self) -> None:
        task = asyncio.create_task(
            self.handler.submit_followup(
                self.run.run_id,
                message="Why is BFS level-order like this?",
                mode="tutor_question",
            )
        )
        await self.orchestrator.wait_until_entered()

        response = await asyncio.wait_for(asyncio.shield(task), timeout=0.01)
        updated_run = self.run_repository.get_by_run_id(self.run.run_id)

        self.assertEqual(response["status"], "accepted")
        self.assertIsNotNone(updated_run)
        assert updated_run is not None
        self.assertEqual(updated_run["status"], "completed")
        self.assertEqual(
            updated_run["sidebar_summary"]["input_summary"],
            "Existing learner summary",
        )
        self.assertEqual(updated_run["generation_revision"], 4)
        self.assertEqual(
            updated_run["sidebar_summary"]["generation_revision"],
            4,
        )
        self.assertEqual(
            self.orchestrator.tutor_calls,
            [(self.run.run_id, "Why is BFS level-order like this?")],
        )
        self.assertEqual(self.orchestrator.revision_calls, [])

        events = self.event_repository.list_by_run_id(self.run.run_id)
        self.assertEqual(events[-1]["event_type"], "run_status")
        self.assertEqual(events[-1]["payload"]["status"], "accepted")

    async def test_submit_followup_rejects_second_tutor_request_while_first_is_in_flight(self) -> None:
        first_task = asyncio.create_task(
            self.handler.submit_followup(
                self.run.run_id,
                message="First tutor question",
                mode="tutor_question",
            )
        )
        await self.orchestrator.wait_until_entered()

        second_response = await self.handler.submit_followup(
            self.run.run_id,
            message="Second tutor question",
            mode="tutor_question",
        )

        self.orchestrator.release()
        first_response = await first_task
        updated_run = await self._wait_for_tutor_idle()

        self.assertEqual(first_response["status"], "accepted")
        self.assertEqual(second_response["status"], "busy")
        self.assertFalse(updated_run["tutor_state"]["in_flight"])
        self.assertEqual(
            self.orchestrator.tutor_calls,
            [(self.run.run_id, "First tutor question")],
        )
        self.assertEqual(self.orchestrator.revision_calls, [])

    async def test_submit_followup_uses_unique_acceptance_event_ids_across_tutor_requests(self) -> None:
        first_task = asyncio.create_task(
            self.handler.submit_followup(
                self.run.run_id,
                message="First tutor question",
                mode="tutor_question",
            )
        )
        await self.orchestrator.wait_until_entered()
        first_events = self.event_repository.list_by_run_id(self.run.run_id)
        first_acceptance_event = first_events[-1]

        self.orchestrator.release()
        await first_task
        await self._wait_for_tutor_idle()

        self.orchestrator = _BlockingTutorOrchestrator()
        self.handler = RunFollowupHandlerAdapter(
            self.run_repository,
            self.event_repository,
            self.orchestrator,
        )

        second_task = asyncio.create_task(
            self.handler.submit_followup(
                self.run.run_id,
                message="Second tutor question",
                mode="tutor_question",
            )
        )
        await self.orchestrator.wait_until_entered()
        second_events = self.event_repository.list_by_run_id(self.run.run_id)
        second_acceptance_event = second_events[-1]

        self.assertEqual(first_acceptance_event["event_type"], "run_status")
        self.assertEqual(second_acceptance_event["event_type"], "run_status")
        self.assertNotEqual(
            first_acceptance_event["event_id"],
            second_acceptance_event["event_id"],
        )

        self.orchestrator.release()
        await second_task


class TestTutorOrchestratorState(unittest.IsolatedAsyncioTestCase):
    async def test_answer_tutor_question_requires_in_flight_tutor_state(self) -> None:
        run_repository = InMemoryRunRepository()
        event_repository = InMemoryEventRepository()
        created_at = datetime.now(UTC).isoformat()
        run = Run(
            run_id="run_tutor_orchestrator_001",
            status="completed",
            current_stage="stage_001",
            tutor_state={},
            created_at=created_at,
            updated_at=created_at,
        )
        run_repository.save(run)
        orchestrator = DemoRunOrchestrator(run_repository, event_repository)

        await orchestrator.answer_tutor_question(
            run.run_id,
            message="Why is DFS deeper first?",
        )

        updated_run = run_repository.get_by_run_id(run.run_id)
        events = event_repository.list_by_run_id(run.run_id)

        self.assertIsNotNone(updated_run)
        assert updated_run is not None
        self.assertEqual(updated_run["tutor_state"], {})
        self.assertEqual(events, [])


class _FailingTutorOrchestrator:
    async def answer_tutor_question(self, run_id: str, *, message: str) -> None:
        raise RuntimeError("Tutor answer generation failed")


class TestTutorLifecycle(unittest.IsolatedAsyncioTestCase):
    async def _wait_for_event(
        self,
        container: DependencyContainer,
        run_id: str,
        event_type: str,
        *,
        stage: str | None = None,
    ) -> dict[str, object]:
        for _ in range(50):
            events = container.event_repository.list_by_run_id(run_id)
            for event in reversed(events):
                if event["event_type"] != event_type:
                    continue
                if stage is not None and event.get("stage") != stage:
                    continue
                return event
            await asyncio.sleep(0.01)
        self.fail(f"Timed out waiting for {event_type}")

    async def test_cancellation_during_in_flight_tutor_question_does_not_emit_tutor_answer_ready(self) -> None:
        container = DependencyContainer()
        handler = container.create_run_followup_handler()
        cancellation_handler = container.create_run_cancellation_handler()

        result = container.create_run_service().execute(
            __import__("app.application.create_run_service", fromlist=["CreateRunCommand"]).CreateRunCommand(
                user_input="Tutor me on BFS vs DFS.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["graph"],
                idempotency_key="tutor-cancel-001",
            )
        )
        await container.orchestrator.advance_run(result.run_id)

        original_answer = container.orchestrator.answer_tutor_question
        entered = asyncio.Event()
        release = asyncio.Event()

        async def blocking_answer(run_id: str, *, message: str) -> None:
            entered.set()
            await release.wait()
            await original_answer(run_id, message=message)

        container.orchestrator.answer_tutor_question = blocking_answer  # type: ignore[method-assign]
        try:
            response = await handler.submit_followup(
                result.run_id,
                message="Why does BFS find shortest paths in unweighted graphs?",
                mode="tutor_question",
            )
            await entered.wait()
            await cancellation_handler.cancel_run(result.run_id)
            release.set()
            await asyncio.sleep(0)
        finally:
            container.orchestrator.answer_tutor_question = original_answer  # type: ignore[method-assign]

        events = container.event_repository.list_by_run_id(result.run_id)
        event_types = [event["event_type"] for event in events]

        self.assertEqual(response["status"], "accepted")
        self.assertIn("run_cancelled", event_types)
        self.assertNotIn("tutor_answer_ready", event_types)

    async def test_tutor_answer_failure_emits_failure_event(self) -> None:
        run_repository = InMemoryRunRepository()
        event_repository = InMemoryEventRepository()
        failing_orchestrator = _FailingTutorOrchestrator()
        handler = RunFollowupHandlerAdapter(run_repository, event_repository, failing_orchestrator)

        created_at = datetime.now(UTC).isoformat()
        run = Run(
            run_id="run_tutor_failure_001",
            status="completed",
            current_stage="stage_001",
            created_at=created_at,
            updated_at=created_at,
        )
        run_repository.save(run)

        response = await handler.submit_followup(
            run.run_id,
            message="Why is topological sort not BFS?",
            mode="tutor_question",
        )
        for _ in range(20):
            events = event_repository.list_by_run_id(run.run_id)
            if any(event["event_type"] == "run_failed" for event in events):
                break
            await asyncio.sleep(0)
        else:
            self.fail("Tutor failure event was not emitted in time")

        failure_event = next(
            event for event in events if event["event_type"] == "run_failed"
        )

        self.assertEqual(response["status"], "accepted")
        self.assertEqual(failure_event["payload"]["status"], "failed")
        self.assertEqual(failure_event["payload"]["failure"]["source"], "tutor_question")
        self.assertIn("Tutor answer generation failed", failure_event["payload"]["failure"]["message"])

    async def test_tutor_answer_ready_event_contains_expected_fields_and_stream_settles(self) -> None:
        container = DependencyContainer()
        result = container.create_run_service().execute(
            __import__("app.application.create_run_service", fromlist=["CreateRunCommand"]).CreateRunCommand(
                user_input="Tutor me on binary tree traversal.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["tree"],
                idempotency_key="tutor-ready-001",
            )
        )
        await container.orchestrator.advance_run(result.run_id)

        response = await container.create_run_followup_handler().submit_followup(
            result.run_id,
            message="What makes inorder different from preorder?",
            mode="tutor_question",
        )
        await self._wait_for_event(
            container,
            result.run_id,
            "run_completed",
            stage="tutor_stage",
        )
        stream_events: list[dict[str, object]] = []
        async for event in container.create_run_event_stream().stream_events(result.run_id):
            stream_events.append(event)

        run_events = container.event_repository.list_by_run_id(result.run_id)
        tutor_ready_event = next(
            event for event in run_events if event["event_type"] == "tutor_answer_ready"
        )
        tutor_completed_event = next(
            event for event in run_events if event["event_type"] == "run_completed"
        )

        self.assertEqual(response["status"], "accepted")
        self.assertEqual(
            sorted(tutor_ready_event["payload"].keys()),
            ["current_stage", "message", "question", "triggered_cards"],
        )
        self.assertEqual(tutor_ready_event["payload"]["question"], "What makes inorder different from preorder?")
        self.assertIsInstance(tutor_ready_event["payload"]["message"], str)
        self.assertEqual(tutor_ready_event["payload"]["current_stage"], result.current_stage)
        self.assertEqual(tutor_ready_event["payload"]["triggered_cards"], [])
        self.assertEqual(stream_events[-2]["event"], "run_completed")
        self.assertEqual(stream_events[-2]["data"]["event_type"], "run_completed")
        self.assertEqual(tutor_completed_event["payload"]["status"], "completed")
