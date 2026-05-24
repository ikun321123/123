from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import DependencyContainer
from app.integrations.planning_agent_client import PlanningAgentClient
from app.integrations.retrieval_client import RetrievalInsufficientGroundingError
from app.persistence.in_memory import InMemoryEventRepository, InMemoryRunRepository
from app.orchestration.demo_orchestrator import DemoRunOrchestrator


class _RecordingPlanningAgentClient(PlanningAgentClient):
    def __init__(self) -> None:
        super().__init__(llm_client=None)
        self.snapshots = []

    async def build_learning_path(
        self,
        *,
        learner_profile: dict[str, object],
        snapshot,
        current_stage: str,
    ) -> dict[str, object]:
        self.snapshots.append(snapshot)
        return await super().build_learning_path(
            learner_profile=learner_profile,
            snapshot=snapshot,
            current_stage=current_stage,
        )


class TestOrchestratorRetrievalSnapshot(unittest.TestCase):
    def test_orchestrator_uses_real_retrieval_snapshot(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="我树和图很弱，准备期末。",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["tree"],
                idempotency_key="orch-snapshot-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        run = container.run_repository.get_by_run_id(result.run_id)
        events = container.event_repository.list_by_run_id(result.run_id)

        self.assertIsNotNone(run)
        assert run is not None
        snapshot = run["retrieval_snapshot_summary"]
        self.assertIsNotNone(snapshot)
        self.assertGreater(snapshot["unit_count"], 0)
        self.assertTrue(all("tree" in unit_id for unit_id in snapshot["unit_ids"]))

        frozen_events = [event for event in events if event["event_type"] == "snapshot_frozen"]
        self.assertEqual(len(frozen_events), 1)
        self.assertEqual(frozen_events[0]["payload"]["unit_count"], snapshot["unit_count"])
        self.assertEqual(frozen_events[0]["payload"]["snapshot_id"], snapshot["snapshot_id"])

    def test_orchestrator_emits_expected_stage_events_in_order(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="我树的遍历和图的搜索总是混。",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["tree", "graph"],
                idempotency_key="orch-sequence-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        run = container.run_repository.get_by_run_id(result.run_id)
        events = container.event_repository.list_by_run_id(result.run_id)

        self.assertIsNotNone(run)
        assert run is not None
        self.assertEqual(run["status"], "completed")
        self.assertTrue(run["learning_path"]["path_title"])

        event_types = [event["event_type"] for event in events]
        ordered_subset = [
            "run_created",
            "run_status",
            "profile_ready",
            "snapshot_frozen",
            "path_ready",
            "run_completed",
        ]

        last_index = -1
        for event_type in ordered_subset:
            current_index = event_types.index(event_type)
            self.assertGreater(current_index, last_index)
            last_index = current_index

        path_events = [event for event in events if event["event_type"] == "path_ready"]
        self.assertEqual(len(path_events), 1)
        self.assertIn("learning_path", path_events[0]["payload"])
        self.assertEqual(
            path_events[0]["payload"]["learning_path"]["path_title"],
            run["learning_path"]["path_title"],
        )
        self.assertIn("tree", run["learning_path"]["path_title"].lower())
        self.assertIn("graph", run["learning_path"]["path_title"].lower())

    def test_orchestrator_stops_before_planning_when_retrieval_has_no_grounding(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="我堆和并查集很弱，准备期末。",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["heap", "union-find"],
                idempotency_key="orch-empty-grounding-001",
            )
        )

        with self.assertRaises(RetrievalInsufficientGroundingError):
            asyncio.run(container.orchestrator.advance_run(result.run_id))

        run = container.run_repository.get_by_run_id(result.run_id)
        events = container.event_repository.list_by_run_id(result.run_id)

        self.assertIsNotNone(run)
        assert run is not None
        self.assertEqual(run["status"], "failed")
        self.assertIsNone(run["learning_path"])
        self.assertIsNotNone(run["retrieval_snapshot_summary"])
        self.assertEqual(run["retrieval_snapshot_summary"]["unit_count"], 0)
        event_types = [event["event_type"] for event in events]
        self.assertIn("snapshot_frozen", event_types)
        self.assertIn("run_failed", event_types)
        self.assertNotIn("path_ready", event_types)
        failed_events = [event for event in events if event["event_type"] == "run_failed"]
        self.assertEqual(len(failed_events), 1)
        self.assertEqual(failed_events[0]["payload"]["status"], "failed")
        self.assertIn("grounded", failed_events[0]["payload"]["message"].lower())

    def test_orchestrator_rehydrates_dict_snapshot_for_planning_after_reload(self) -> None:
        run_repository = InMemoryRunRepository(
            seed_runs=[
                {
                    "run_id": "run_rehydrated_001",
                    "idempotency_key": "rehydrated-snapshot-001",
                    "status": "streaming",
                    "current_stage": "stage_1_foundation",
                    "learner_profile": {
                        "weak_topics": ["tree", "graph"],
                        "goal_type": "final-exam",
                        "preferred_resource_style": ["explanation", "code-demo"],
                    },
                    "retrieval_snapshot_summary": {
                        "snapshot_id": "snapshot_rehydrated_001",
                        "knowledge_version": "2026-05-09.1",
                        "unit_count": 2,
                        "unit_ids": [
                            "tree-preorder-traversal-concept-v1",
                            "graph-bfs-vs-dfs-concept-v1",
                        ],
                        "matched_units": [
                            {
                                "unit_id": "tree-preorder-traversal-concept-v1",
                                "version": "2026-05-09.1",
                                "reason": "topic_match",
                                "topic": "tree",
                                "resource_affinity": ["explanation"],
                            }
                        ],
                        "affinity_buckets": {
                            "explanation": [
                                {
                                    "unit_id": "tree-preorder-traversal-concept-v1",
                                    "version": "2026-05-09.1",
                                    "reason": "topic_match",
                                    "topic": "tree",
                                    "resource_affinity": ["explanation"],
                                }
                            ]
                        },
                    },
                    "learning_path": {},
                    "cards_by_stage": {"stage_1_foundation": []},
                    "sidebar_summary": {"latest_key_events": []},
                    "timeouts": {},
                    "cancel_state": "active",
                    "created_at": "2026-05-19T00:00:00+00:00",
                    "updated_at": "2026-05-19T00:00:00+00:00",
                }
            ]
        )
        event_repository = InMemoryEventRepository()
        planning_agent_client = _RecordingPlanningAgentClient()
        orchestrator = DemoRunOrchestrator(
            run_repository,
            event_repository,
            retrieval_client=None,
            generation_agent_client=None,
            planning_agent_client=planning_agent_client,
        )

        asyncio.run(orchestrator.advance_run("run_rehydrated_001"))

        run = run_repository.get_by_run_id("run_rehydrated_001")
        self.assertIsNotNone(run)
        assert run is not None
        self.assertEqual(run["status"], "completed")
        self.assertTrue(run["learning_path"]["path_title"])
        self.assertEqual(len(planning_agent_client.snapshots), 1)
        snapshot = planning_agent_client.snapshots[0]
        self.assertEqual(type(snapshot).__name__, "RetrievalSnapshot")
        self.assertEqual(snapshot.snapshot_id, "snapshot_rehydrated_001")
        self.assertEqual(snapshot.unit_count, 2)


if __name__ == "__main__":
    unittest.main()
