from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import DependencyContainer
from app.domain.models import ResourceCard
from app.domain.models.task import QueueTask
from app.integrations.llm_generation_client import LlmConfigurationError


class TestFollowupSnapshotRefresh(unittest.TestCase):
    @staticmethod
    async def _wait_for_tutor_settled_event(
        container: DependencyContainer,
        run_id: str,
    ) -> dict[str, object]:
        for _ in range(50):
            events = container.event_repository.list_by_run_id(run_id)
            for event in reversed(events):
                if event.get("stage") != "tutor_stage":
                    continue
                if event["event_type"] in {"tutor_answer_ready", "run_completed", "run_failed"}:
                    return event
            await asyncio.sleep(0.01)
        raise AssertionError("Timed out waiting for tutor-stage event")

    def test_create_run_builds_one_idempotent_task_graph_on_revision_one(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        service = container.create_run_service()

        first = service.execute(
            CreateRunCommand(
                user_input="I need a study pack for trees and graphs.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["tree", "graph"],
                idempotency_key="task-graph-idempotent-001",
            )
        )
        second = service.execute(
            CreateRunCommand(
                user_input="I need a study pack for trees and graphs.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["tree", "graph"],
                idempotency_key="task-graph-idempotent-001",
            )
        )

        self.assertEqual(first.run_id, second.run_id)

        asyncio.run(container.orchestrator.advance_run(first.run_id))
        asyncio.run(container.orchestrator.advance_run(second.run_id))

        run = container.run_repository.get_by_run_id(first.run_id)
        tasks = container.task_repository.list_by_run(first.run_id)

        self.assertIsNotNone(run)
        assert run is not None
        self.assertEqual(run["generation_revision"], 1)
        self.assertEqual({task.generation_revision for task in tasks}, {1})
        expected_task_ids = {
            f"task_snapshot_{first.run_id}_1",
            f"task_plan_{first.run_id}_1",
            f"task_quality_{first.run_id}_1",
            f"task_core_learning_path_{first.run_id}_1",
            f"task_core_concept_explainer_{first.run_id}_1",
            f"task_core_knowledge_map_{first.run_id}_1",
            f"task_core_practice_set_{first.run_id}_1",
            f"task_core_code_demo_{first.run_id}_1",
            f"task_extended_extension_reading_{first.run_id}_1",
            f"task_extended_project_brief_{first.run_id}_1",
            f"task_extended_media_asset_{first.run_id}_1",
        }
        self.assertEqual({task.task_id for task in tasks}, expected_task_ids)
        self.assertEqual(len(tasks), len(expected_task_ids))

    def test_refresh_creates_revision_scoped_regeneration_task_and_preserves_slot_identity(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="Refresh one card without changing its slot identity.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["tree", "graph"],
                idempotency_key="task-graph-refresh-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        run_before = container.run_repository.get_by_run_id(result.run_id)
        self.assertIsNotNone(run_before)
        assert run_before is not None
        stage_id = run_before["current_stage"]
        target_card = next(
            card
            for card in run_before["cards_by_stage"][stage_id]
            if card["card_type"] == "concept_explainer"
        )

        asyncio.run(
            container.create_run_card_regeneration_handler().regenerate_card(
                result.run_id,
                card_id=target_card["card_id"],
                stage_id=stage_id,
            )
        )

        run_after = container.run_repository.get_by_run_id(result.run_id)
        tasks = container.task_repository.list_by_run(result.run_id)

        self.assertIsNotNone(run_after)
        assert run_after is not None
        self.assertEqual(run_after["generation_revision"], run_before["generation_revision"] + 1)
        refreshed_card = next(
            card
            for card in run_after["cards_by_stage"][stage_id]
            if card["slot_key"] == target_card["slot_key"]
        )
        self.assertEqual(refreshed_card["slot_key"], target_card["slot_key"])
        regen_tasks = [task for task in tasks if task.task_type == "regenerate_card_task"]
        self.assertEqual(len(regen_tasks), 1)
        self.assertEqual(regen_tasks[0].generation_revision, run_after["generation_revision"])

    def test_followup_creates_new_revision_new_snapshot_and_new_graph(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="Build a study pack, then revise it with followup.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["tree", "graph"],
                idempotency_key="task-graph-followup-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        run_before = container.run_repository.get_by_run_id(result.run_id)
        tasks_before = container.task_repository.list_by_run(result.run_id)

        self.assertIsNotNone(run_before)
        assert run_before is not None
        prior_revision = run_before["generation_revision"]
        prior_snapshot_id = run_before["retrieval_snapshot_summary"]["snapshot_id"]

        asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="Focus on binary tree traversal first and add harder practice next.",
            )
        )

        run_after = container.run_repository.get_by_run_id(result.run_id)
        tasks_after = container.task_repository.list_by_run(result.run_id)

        self.assertIsNotNone(run_after)
        assert run_after is not None
        self.assertEqual(run_after["generation_revision"], prior_revision + 1)
        self.assertNotEqual(
            run_after["retrieval_snapshot_summary"]["snapshot_id"],
            prior_snapshot_id,
        )
        self.assertGreater(len(tasks_after), len(tasks_before))
        latest_revision = run_after["generation_revision"]
        latest_tasks = [task for task in tasks_after if task.generation_revision == latest_revision]
        self.assertTrue(any(task.task_type == "freeze_snapshot_task" for task in latest_tasks))
        self.assertTrue(any(task.task_type == "planning_task" for task in latest_tasks))
        self.assertTrue(any(task.task_type == "quality_check_task" for task in latest_tasks))
        self.assertTrue(any(task.task_type == "generate_core_card_task" for task in latest_tasks))
        self.assertTrue(any(task.task_type == "generate_extended_card_task" for task in latest_tasks))
        self.assertEqual(
            {
                task.task_id
                for task in latest_tasks
            },
            {
                f"task_snapshot_{result.run_id}_{latest_revision}",
                f"task_plan_{result.run_id}_{latest_revision}",
                f"task_quality_{result.run_id}_{latest_revision}",
                f"task_core_learning_path_{result.run_id}_{latest_revision}",
                f"task_core_concept_explainer_{result.run_id}_{latest_revision}",
                f"task_core_knowledge_map_{result.run_id}_{latest_revision}",
                f"task_core_practice_set_{result.run_id}_{latest_revision}",
                f"task_core_code_demo_{result.run_id}_{latest_revision}",
                f"task_extended_extension_reading_{result.run_id}_{latest_revision}",
                f"task_extended_project_brief_{result.run_id}_{latest_revision}",
                f"task_extended_media_asset_{result.run_id}_{latest_revision}",
            },
        )

    def test_tutor_followup_keeps_existing_revision_and_task_graph(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="Build a study pack, then ask a tutor question.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["tree", "graph"],
                idempotency_key="task-graph-tutor-followup-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        run_before = container.run_repository.get_by_run_id(result.run_id)
        tasks_before = container.task_repository.list_by_run(result.run_id)

        self.assertIsNotNone(run_before)
        assert run_before is not None
        prior_revision = run_before["generation_revision"]
        prior_task_ids = {task.task_id for task in tasks_before}

        asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="Can you explain why preorder differs from inorder?",
                mode="tutor_question",
            )
        )
        asyncio.run(self._wait_for_tutor_settled_event(container, result.run_id))

        run_after = container.run_repository.get_by_run_id(result.run_id)
        tasks_after = container.task_repository.list_by_run(result.run_id)

        self.assertIsNotNone(run_after)
        assert run_after is not None
        self.assertEqual(run_after["generation_revision"], prior_revision)
        self.assertEqual({task.task_id for task in tasks_after}, prior_task_ids)

    def test_late_results_from_prior_revisions_do_not_overwrite_current_cards(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="Protect current cards from stale writes.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["tree", "graph"],
                idempotency_key="task-graph-stale-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        run_before = container.run_repository.get_by_run_id(result.run_id)
        self.assertIsNotNone(run_before)
        assert run_before is not None
        stage_id = run_before["current_stage"]
        current_card = next(
            card
            for card in run_before["cards_by_stage"][stage_id]
            if card["card_type"] == "concept_explainer"
        )
        stale_revision = run_before["generation_revision"]

        asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="Shift the emphasis toward traversal ordering.",
            )
        )

        run_after_followup = container.run_repository.get_by_run_id(result.run_id)
        self.assertIsNotNone(run_after_followup)
        assert run_after_followup is not None

        stale_task = QueueTask(
            task_id="stale_regen_task",
            run_id=result.run_id,
            task_type="regenerate_card_task",
            stage_id=stage_id,
            target_card_type="concept_explainer",
            generation_revision=stale_revision,
            snapshot_id=run_before["retrieval_snapshot_summary"]["snapshot_id"],
            payload={"target_card_type": "concept_explainer"},
            created_at="2026-05-19T00:00:00+00:00",
            updated_at="2026-05-19T00:00:00+00:00",
        )
        stale_card = ResourceCard.from_mapping(
            {
                **current_card,
                "title": "STALE TITLE SHOULD NOT WIN",
            }
        )

        accepted = asyncio.run(
            container.task_worker.apply_result(
                stale_task,
                {"card": stale_card.to_dict()},
            )
        )
        run_after_stale = container.run_repository.get_by_run_id(result.run_id)

        self.assertFalse(accepted)
        self.assertIsNotNone(run_after_stale)
        assert run_after_stale is not None
        current_stage_cards = run_after_stale["cards_by_stage"][stage_id]
        updated_card = next(
            card
            for card in current_stage_cards
            if card["slot_key"] == current_card["slot_key"]
        )
        self.assertNotEqual(updated_card["title"], "STALE TITLE SHOULD NOT WIN")

    def test_advance_run_queue_path_revalidates_llm_config(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="Use an existing run that still needs config validation.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["tree"],
                idempotency_key="task-graph-config-validation-001",
            )
        )

        original_validator = container.orchestrator._validate_llm_configuration_if_enabled

        def raising_validator() -> None:
            raise LlmConfigurationError("missing API key")

        container.orchestrator._validate_llm_configuration_if_enabled = raising_validator  # type: ignore[method-assign]
        try:
            with self.assertRaises(LlmConfigurationError):
                asyncio.run(container.orchestrator.advance_run(result.run_id))
        finally:
            container.orchestrator._validate_llm_configuration_if_enabled = original_validator  # type: ignore[method-assign]

    def test_sse_visible_terminal_states_align_with_run_status(self) -> None:
        success_container = DependencyContainer(storage_mode="memory")
        success_result = success_container.create_run_service().execute(
            CreateRunCommand(
                user_input="Finish a normal study pack.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["tree", "graph"],
                idempotency_key="task-graph-terminal-success-001",
            )
        )

        asyncio.run(success_container.orchestrator.advance_run(success_result.run_id))

        success_run = success_container.run_repository.get_by_run_id(success_result.run_id)
        success_stream = asyncio.run(self._collect_stream_events(success_container, success_result.run_id))

        self.assertIsNotNone(success_run)
        assert success_run is not None
        self.assertEqual(success_run["status"], "completed")
        self.assertEqual(success_stream[-2]["event"], "run_completed")
        self.assertEqual(success_stream[-2]["data"]["payload"]["status"], success_run["status"])

        failure_container = DependencyContainer(storage_mode="memory")
        failure_result = failure_container.create_run_service().execute(
            CreateRunCommand(
                user_input="Try a pack with no grounded retrieval.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["heap", "union-find"],
                idempotency_key="task-graph-terminal-failure-001",
            )
        )

        with self.assertRaises(Exception):
            asyncio.run(failure_container.orchestrator.advance_run(failure_result.run_id))

        failure_run = failure_container.run_repository.get_by_run_id(failure_result.run_id)
        failure_stream = asyncio.run(self._collect_stream_events(failure_container, failure_result.run_id))

        self.assertIsNotNone(failure_run)
        assert failure_run is not None
        self.assertEqual(failure_run["status"], "failed")
        self.assertEqual(failure_stream[-2]["event"], "run_failed")
        self.assertEqual(failure_stream[-2]["data"]["payload"]["status"], failure_run["status"])
        self.assertEqual(
            failure_stream[-2]["data"]["payload"]["failure"]["message"],
            "Retrieval snapshot did not contain enough grounded units to start planning.",
        )

        partial_container = DependencyContainer(storage_mode="memory")
        partial_result = partial_container.create_run_service().execute(
            CreateRunCommand(
                user_input="Produce a partially completed run.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["tree", "graph"],
                idempotency_key="task-graph-terminal-partial-001",
            )
        )

        asyncio.run(partial_container.orchestrator.advance_run(partial_result.run_id))
        partial_run_model = partial_container.run_repository.get_model_by_run_id(partial_result.run_id)
        self.assertIsNotNone(partial_run_model)
        assert partial_run_model is not None
        partial_run_model.status = "streaming"
        partial_container.run_repository.save(partial_run_model)
        partial_quality_task = partial_container.task_repository.get(
            f"task_quality_{partial_result.run_id}_{partial_run_model.generation_revision}"
        )
        self.assertIsNotNone(partial_quality_task)
        assert partial_quality_task is not None
        partial_quality_task.status = "failed"
        partial_quality_task.error = {"message": "forced quality failure"}
        partial_container.task_repository.save(partial_quality_task)
        failed_card_task = partial_container.task_repository.get(
            f"task_core_concept_explainer_{partial_result.run_id}_{partial_run_model.generation_revision}"
        )
        self.assertIsNotNone(failed_card_task)
        assert failed_card_task is not None
        failed_card_task.status = "failed"
        failed_card_task.error = {"message": "forced card failure"}
        partial_container.task_repository.save(failed_card_task)

        asyncio.run(
            partial_container.orchestrator._finalize_graph_run(  # type: ignore[attr-defined]
                partial_result.run_id,
                stage_id=partial_run_model.current_stage,
                quality_task_id=partial_quality_task.task_id,
                plan_task_id=f"task_plan_{partial_result.run_id}_{partial_run_model.generation_revision}",
                completed_message="unused",
                completed_sidebar_event="unused",
            )
        )

        partial_run = partial_container.run_repository.get_by_run_id(partial_result.run_id)
        partial_stream = asyncio.run(self._collect_stream_events(partial_container, partial_result.run_id))
        self.assertIsNotNone(partial_run)
        assert partial_run is not None
        self.assertEqual(partial_run["status"], "partial_completed")

    def test_finalize_graph_run_surfaces_real_planning_failure_message(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        result = container.create_run_service().execute(
            CreateRunCommand(
                user_input="Timeout during planning.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["tree", "graph"],
                idempotency_key="task-graph-terminal-planning-timeout-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))
        run_model = container.run_repository.get_model_by_run_id(result.run_id)
        self.assertIsNotNone(run_model)
        assert run_model is not None
        run_model.status = "streaming"
        container.run_repository.save(run_model)

        plan_task = container.task_repository.get(
            f"task_plan_{result.run_id}_{run_model.generation_revision}"
        )
        self.assertIsNotNone(plan_task)
        assert plan_task is not None
        plan_task.status = "failed"
        plan_task.error = {"message": "The read operation timed out"}
        container.task_repository.save(plan_task)

        asyncio.run(
            container.orchestrator._finalize_graph_run(  # type: ignore[attr-defined]
                result.run_id,
                stage_id=run_model.current_stage,
                quality_task_id=f"task_quality_{result.run_id}_{run_model.generation_revision}",
                plan_task_id=plan_task.task_id,
                completed_message="unused",
                completed_sidebar_event="unused",
            )
        )

        failed_run = container.run_repository.get_by_run_id(result.run_id)
        failed_stream = asyncio.run(self._collect_stream_events(container, result.run_id))
        self.assertIsNotNone(failed_run)
        assert failed_run is not None
        self.assertEqual(failed_run["status"], "failed")
        self.assertEqual(
            failed_run["sidebar_summary"]["latest_key_events"][-1],
            "Planning failed: The read operation timed out",
        )
        self.assertEqual(
            failed_run["sidebar_summary"]["failure"]["message"],
            "The read operation timed out",
        )
        failed_event = next(
            event for event in reversed(failed_stream) if event["event"] == "run_failed"
        )
        self.assertEqual(
            failed_event["data"]["payload"]["message"],
            "The read operation timed out",
        )
        self.assertEqual(
            failed_event["data"]["payload"]["failure"]["message"],
            "The read operation timed out",
        )

        cancelled_container = DependencyContainer(storage_mode="memory")
        cancelled_result = cancelled_container.create_run_service().execute(
            CreateRunCommand(
                user_input="Cancel a run and verify stream visibility.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["tree", "graph"],
                idempotency_key="task-graph-terminal-cancelled-001",
            )
        )

        asyncio.run(
            cancelled_container.create_run_cancellation_handler().cancel_run(cancelled_result.run_id)
        )
        cancelled_run = cancelled_container.run_repository.get_by_run_id(cancelled_result.run_id)
        cancelled_stream = asyncio.run(
            self._collect_stream_events(cancelled_container, cancelled_result.run_id)
        )
        self.assertIsNotNone(cancelled_run)
        assert cancelled_run is not None
        self.assertEqual(cancelled_run["status"], "cancelled")
        self.assertEqual(cancelled_stream[-2]["event"], "run_cancelled")
        self.assertEqual(
            cancelled_stream[-2]["data"]["payload"]["status"],
            cancelled_run["status"],
        )

    async def _collect_stream_events(
        self,
        container: DependencyContainer,
        run_id: str,
    ) -> list[dict[str, object]]:
        events: list[dict[str, object]] = []
        async for event in container.create_run_event_stream().stream_events(run_id):
            events.append(event)
        return events


if __name__ == "__main__":
    unittest.main()
