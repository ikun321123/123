from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests.fixture_loader import load_fixture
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
        snapshot = RetrievalSnapshot.from_mapping(
            load_fixture("retrieval_snapshots", "create_run_snapshot.json")
        )
        llm_client = _StubLlmClient(
            load_fixture("model_outputs", "learning_path_valid.json")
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

        self.assertEqual(
            learning_path["path_title"],
            "Clarify traversal vs search, then reinforce with practice and code",
        )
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
                "snapshot_id": "snapshot_create_run_001",
                "knowledge_version": "2026-05-09.1",
                "unit_count": 3,
                "unit_ids": [
                    "tree-preorder-traversal-concept-v1",
                    "graph-bfs-vs-dfs-concept-v1",
                    "graph-adjacency-list-concept-v1",
                ],
                "matched_units": snapshot.matched_units,
                "affinity_buckets": snapshot.affinity_buckets,
            },
        )
        self.assertIn("Return only a single valid JSON object", call["system_prompt"])
        self.assertIn("Do not wrap the result in a top-level \"learning_path\" property", call["system_prompt"])
        self.assertIn("The top-level JSON object must contain these fields directly", call["system_prompt"])
        self.assertIn("\"path_title\": string", call["system_prompt"])
        self.assertIn("\"estimated_total_time\": string", call["system_prompt"])
        self.assertIn("\"current_stage_index\": integer", call["system_prompt"])
        self.assertIn("\"stages\": array of objects", call["system_prompt"])
        self.assertIn("Each object inside \"stages\" must contain exactly these fields", call["system_prompt"])
        self.assertIn("\"stage_id\": string", call["system_prompt"])
        self.assertIn("\"label\": string", call["system_prompt"])
        self.assertIn("\"status\": string", call["system_prompt"])
        self.assertIn("\"goal\": string", call["system_prompt"])
        self.assertIn("\"stage_title\", \"stage_description\", \"estimated_time\", \"unit_ids\", or \"resource_styles\"", call["system_prompt"])
        self.assertIn("Do not wrap the JSON in markdown fences", call["system_prompt"])
        self.assertIn("Do not include any explanation", call["system_prompt"])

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
        snapshot = RetrievalSnapshot.from_mapping(
            load_fixture("retrieval_snapshots", "empty_retrieval_snapshot.json")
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
