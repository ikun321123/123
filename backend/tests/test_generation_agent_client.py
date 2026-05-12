from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models import RetrievalSnapshot
from app.integrations.generation_agent_client import GenerationAgentClient


class TestGenerationAgentClient(unittest.TestCase):
    def test_generation_agent_supports_all_core_card_types(self) -> None:
        client = GenerationAgentClient()
        snapshot = RetrievalSnapshot(
            snapshot_id="snapshot_001",
            knowledge_version="2026-05-09.1",
            unit_count=2,
            unit_ids=["tree-preorder-traversal-concept-v1", "graph-bfs-vs-dfs-concept-v1"],
            matched_units=[
                {
                    "unit_id": "tree-preorder-traversal-concept-v1",
                    "version": "2026-05-09.1",
                    "reason": "topic_match",
                    "topic": "tree",
                    "resource_affinity": ["explanation", "code-demo"],
                },
                {
                    "unit_id": "graph-bfs-vs-dfs-concept-v1",
                    "version": "2026-05-09.1",
                    "reason": "topic_match",
                    "topic": "graph",
                    "resource_affinity": ["knowledge-map", "quiz", "learning-path"],
                },
            ],
            affinity_buckets={
                "explanation": [
                    {
                        "unit_id": "tree-preorder-traversal-concept-v1",
                        "version": "2026-05-09.1",
                        "reason": "topic_match",
                        "topic": "tree",
                        "resource_affinity": ["explanation", "code-demo"],
                    }
                ],
                "code-demo": [
                    {
                        "unit_id": "tree-preorder-traversal-concept-v1",
                        "version": "2026-05-09.1",
                        "reason": "topic_match",
                        "topic": "tree",
                        "resource_affinity": ["explanation", "code-demo"],
                    }
                ],
                "knowledge-map": [
                    {
                        "unit_id": "graph-bfs-vs-dfs-concept-v1",
                        "version": "2026-05-09.1",
                        "reason": "topic_match",
                        "topic": "graph",
                        "resource_affinity": ["knowledge-map", "quiz", "learning-path"],
                    }
                ],
                "quiz": [
                    {
                        "unit_id": "graph-bfs-vs-dfs-concept-v1",
                        "version": "2026-05-09.1",
                        "reason": "topic_match",
                        "topic": "graph",
                        "resource_affinity": ["knowledge-map", "quiz", "learning-path"],
                    }
                ],
                "learning-path": [
                    {
                        "unit_id": "graph-bfs-vs-dfs-concept-v1",
                        "version": "2026-05-09.1",
                        "reason": "topic_match",
                        "topic": "graph",
                        "resource_affinity": ["knowledge-map", "quiz", "learning-path"],
                    }
                ],
            },
        )

        learning_path = {
            "path_title": "Clarify traversal vs search, then reinforce with practice and code",
            "estimated_total_time": "18 minutes",
            "current_stage_index": 1,
            "stages": [
                {
                    "stage_id": "stage_1_foundation",
                    "label": "Clarify core distinctions",
                    "status": "current",
                    "goal": "Separate traversal mechanics from search strategy.",
                }
            ],
        }

        generated_cards = client.generate_stage_cards(
            run_id="run_001",
            stage_id="stage_1_foundation",
            learner_profile={"weak_topics": ["tree", "graph"]},
            snapshot=snapshot,
            learning_path=learning_path,
        )

        generated_types = {card.card_type for card in generated_cards}
        self.assertEqual(
            generated_types,
            {
                "learning_path",
                "concept_explainer",
                "knowledge_map",
                "practice_set",
                "code_demo",
            },
        )
        self.assertTrue(all(card.citations for card in generated_cards))

    def test_generation_agent_supports_extended_competition_resources(self) -> None:
        client = GenerationAgentClient()
        snapshot = RetrievalSnapshot(
            snapshot_id="snapshot_002",
            knowledge_version="2026-05-09.1",
            unit_count=1,
            unit_ids=["graph-bfs-vs-dfs-concept-v1"],
            matched_units=[
                {
                    "unit_id": "graph-bfs-vs-dfs-concept-v1",
                    "version": "2026-05-09.1",
                    "reason": "topic_match",
                    "topic": "graph",
                    "resource_affinity": ["knowledge-map", "quiz", "learning-path"],
                }
            ],
            affinity_buckets={
                "knowledge-map": [
                    {
                        "unit_id": "graph-bfs-vs-dfs-concept-v1",
                        "version": "2026-05-09.1",
                        "reason": "topic_match",
                        "topic": "graph",
                        "resource_affinity": ["knowledge-map", "quiz", "learning-path"],
                    }
                ]
            },
        )

        extended_cards = client.generate_extended_cards(
            run_id="run_002",
            stage_id="stage_1_foundation",
            learner_profile={"weak_topics": ["graph"]},
            snapshot=snapshot,
        )

        generated_types = {card.card_type for card in extended_cards}
        self.assertEqual(
            generated_types,
            {
                "extension_reading",
                "project_brief",
                "media_asset",
            },
        )
        self.assertTrue(all(card.citations for card in extended_cards))


if __name__ == "__main__":
    unittest.main()
