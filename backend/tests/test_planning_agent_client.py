from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models import RetrievalSnapshot
from app.integrations.planning_agent_client import PlanningAgentClient
from app.integrations.retrieval_client import RetrievalInsufficientGroundingError


class _StubLlmClient:
    def __init__(self, response: dict[str, object]) -> None:
        self.response = response
        self.calls: list[dict[str, object]] = []

    async def generate_structured_json(
        self,
        *,
        task_type: str,
        system_prompt: str,
        task_context: dict[str, object],
        grounding_payload: dict[str, object],
        schema_name: str,
    ) -> dict[str, object]:
        self.calls.append(
            {
                "task_type": task_type,
                "system_prompt": system_prompt,
                "task_context": task_context,
                "grounding_payload": grounding_payload,
                "schema_name": schema_name,
            }
        )
        return self.response


class TestPlanningAgentClient(unittest.TestCase):
    def test_planning_agent_uses_injected_llm_client_and_validates_learning_path(self) -> None:
        snapshot = RetrievalSnapshot(
            snapshot_id="snapshot_001",
            knowledge_version="2026-05-09.1",
            unit_count=2,
            unit_ids=[
                "tree-preorder-traversal-concept-v1",
                "graph-bfs-vs-dfs-concept-v1",
            ],
            matched_units=[
                {
                    "unit_id": "tree-preorder-traversal-concept-v1",
                    "version": "2026-05-09.1",
                    "reason": "topic_match",
                    "topic": "tree",
                    "resource_affinity": ["explanation"],
                },
                {
                    "unit_id": "graph-bfs-vs-dfs-concept-v1",
                    "version": "2026-05-09.1",
                    "reason": "topic_match",
                    "topic": "graph",
                    "resource_affinity": ["code-demo"],
                },
            ],
            affinity_buckets={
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
        )
        llm_client = _StubLlmClient(
            {
                "path_title": "Separate tree traversal from graph search",
                "estimated_total_time": "18 minutes",
                "current_stage_index": 1,
                "stages": [
                    {
                        "stage_id": "stage_1_foundation",
                        "label": "Clarify core distinctions",
                        "status": "current",
                        "goal": "Separate traversal order from search strategy.",
                    },
                    {
                        "stage_id": "stage_2_practice",
                        "label": "Practice and validate",
                        "status": "upcoming",
                        "goal": "Use grounded exercises to confirm the distinction.",
                    },
                ],
            }
        )
        client = PlanningAgentClient(llm_client=llm_client)

        learning_path = asyncio.run(
            client.build_learning_path(
                learner_profile={
                    "weak_topics": ["tree", "graph"],
                    "goal_type": "final-exam",
                    "preferred_resource_style": ["explanation", "code-demo"],
                },
                snapshot=snapshot,
                current_stage="stage_1_foundation",
            )
        )

        self.assertEqual(learning_path["path_title"], "Separate tree traversal from graph search")
        self.assertEqual(learning_path["stages"][0]["stage_id"], "stage_1_foundation")
        self.assertEqual(len(llm_client.calls), 1)
        call = llm_client.calls[0]
        self.assertEqual(call["schema_name"], "learning_path")
        self.assertEqual(call["task_type"], "planning_task")
        self.assertEqual(
            call["task_context"],
            {
                "learner_profile": {
                    "weak_topics": ["tree", "graph"],
                    "goal_type": "final-exam",
                    "preferred_resource_style": ["explanation", "code-demo"],
                },
                "current_stage": "stage_1_foundation",
            },
        )
        self.assertEqual(
            call["grounding_payload"],
            {
                "snapshot_id": "snapshot_001",
                "knowledge_version": "2026-05-09.1",
                "unit_count": 2,
                "unit_ids": [
                    "tree-preorder-traversal-concept-v1",
                    "graph-bfs-vs-dfs-concept-v1",
                ],
                "matched_units": snapshot.matched_units,
                "affinity_buckets": snapshot.affinity_buckets,
            },
        )

    def test_planning_agent_rejects_empty_retrieval_snapshot_before_planning(self) -> None:
        llm_client = _StubLlmClient(
            {
                "path_title": "Should not be used",
                "estimated_total_time": "18 minutes",
                "current_stage_index": 1,
                "stages": [],
            }
        )
        client = PlanningAgentClient(llm_client=llm_client)
        snapshot = RetrievalSnapshot(
            snapshot_id="snapshot_empty",
            knowledge_version="2026-05-09.1",
            unit_count=0,
            unit_ids=[],
            matched_units=[],
            affinity_buckets={},
        )

        with self.assertRaises(RetrievalInsufficientGroundingError):
            asyncio.run(
                client.build_learning_path(
                    learner_profile={
                        "weak_topics": ["heap"],
                        "goal_type": "final-exam",
                    },
                    snapshot=snapshot,
                    current_stage="stage_1_foundation",
                )
            )

        self.assertEqual(llm_client.calls, [])


if __name__ == "__main__":
    unittest.main()
