from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models import RetrievalSnapshot
from app.integrations.generation_agent_client import GenerationAgentClient


class _RecordingLlmClient:
    def __init__(self, responses: dict[str, dict[str, object]] | None = None, failures: dict[str, Exception] | None = None) -> None:
        self.responses = responses or {}
        self.failures = failures or {}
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
        if schema_name in self.failures:
            raise self.failures[schema_name]
        return dict(self.responses[schema_name])


class TestGenerationAgentClient(unittest.TestCase):
    def setUp(self) -> None:
        self.snapshot = RetrievalSnapshot(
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
        self.learning_path = {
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

    def test_generation_agent_uses_injected_llm_client_for_non_learning_path_core_bodies(self) -> None:
        llm_client = _RecordingLlmClient(
            responses={
                "concept_explainer_body": {
                    "body_type": "concept_explainer_body",
                    "diagnosis": {
                        "weak_point_summary": "Traversal and search are blending together.",
                        "why_this_happens": "The visit order and data structure are being remembered separately.",
                    },
                    "core_explanation": {
                        "headline": "Separate level expansion from deep-path exploration",
                        "paragraphs": ["BFS expands by layer.", "DFS commits to a path first."],
                    },
                    "key_points": ["BFS uses a queue", "DFS uses a stack", "Traversal order still matters"],
                    "common_traps": ["Treating preorder as level order"],
                    "mini_example": {
                        "prompt": "Why is level order closer to BFS?",
                        "answer": "Both expand outward one layer at a time.",
                    },
                    "next_bridge": "Use the practice card next.",
                },
                "knowledge_map_body": {
                    "body_type": "knowledge_map_body",
                    "map_title": "Traversal and search relationship map",
                    "map_mode": "concept_graph",
                    "nodes": [
                        {"id": "bfs", "label": "BFS", "kind": "method"},
                        {"id": "dfs", "label": "DFS", "kind": "method"},
                    ],
                    "edges": [{"from": "bfs", "to": "dfs", "label": "contrast"}],
                    "focus_nodes": ["bfs", "dfs"],
                    "reading_hint": "Track layer expansion first.",
                },
                "practice_set_body": {
                    "body_type": "practice_set_body",
                    "goal": "Differentiate BFS and DFS quickly.",
                    "difficulty": "foundation",
                    "questions": [
                        {
                            "question_id": "q_bfs_001",
                            "type": "single_answer",
                            "prompt": "Which one finds the fewest edges in an unweighted graph?",
                            "options": ["BFS", "DFS"],
                            "answer": "BFS",
                            "hint": "Think in layers.",
                        }
                    ],
                    "success_criteria": "Name the data structure and search order.",
                    "next_bridge": "Return to the explanation after answering.",
                },
                "code_demo_body": {
                    "body_type": "code_demo_body",
                    "language": "cpp",
                    "scenario": "Show preorder with a minimal recursive example.",
                    "snippet": "visit(root);",
                    "line_notes": [{"line_ref": "visit(root);", "note": "Visit before recursion."}],
                    "implementation_focus": ["Visit position", "Base case"],
                    "common_bug": "Moving visit later changes the traversal.",
                    "next_bridge": "Compare the snippet with the practice card.",
                },
            }
        )
        client = GenerationAgentClient(llm_client=llm_client)

        generated_cards = asyncio.run(
            client.generate_stage_cards(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
            )
        )

        self.assertEqual(len(llm_client.calls), 4)
        self.assertEqual({call["schema_name"] for call in llm_client.calls}, {"concept_explainer_body", "knowledge_map_body", "practice_set_body", "code_demo_body"})
        self.assertEqual(generated_cards[0].card_type, "learning_path")
        self.assertEqual(generated_cards[0].body["path_title"], self.learning_path["path_title"])

    def test_generation_agent_returns_failed_placeholder_when_body_validation_fails(self) -> None:
        llm_client = _RecordingLlmClient(
            responses={
                "concept_explainer_body": {
                    "body_type": "concept_explainer_body",
                    "diagnosis": {
                        "weak_point_summary": "Traversal and search are blending together.",
                        "why_this_happens": "The visit order and data structure are being remembered separately.",
                    },
                    "core_explanation": {
                        "headline": "Separate level expansion from deep-path exploration",
                        "paragraphs": ["BFS expands by layer.", "DFS commits to a path first."],
                    },
                    "key_points": ["BFS uses a queue", "DFS uses a stack", "Traversal order still matters"],
                    "common_traps": ["Treating preorder as level order"],
                    "mini_example": {
                        "prompt": "Why is level order closer to BFS?",
                        "answer": "Both expand outward one layer at a time.",
                    },
                    "next_bridge": "Use the practice card next.",
                },
                "knowledge_map_body": {
                    "body_type": "knowledge_map_body",
                    "map_title": "Broken map",
                    "map_mode": "concept_graph",
                    "nodes": [{"id": "bfs", "label": "BFS", "kind": "method"}],
                    "edges": [],
                    "focus_nodes": ["bfs"],
                },
                "practice_set_body": {
                    "body_type": "practice_set_body",
                    "goal": "Differentiate BFS and DFS quickly.",
                    "difficulty": "foundation",
                    "questions": [
                        {
                            "question_id": "q_bfs_001",
                            "type": "single_answer",
                            "prompt": "Which one finds the fewest edges in an unweighted graph?",
                            "options": ["BFS", "DFS"],
                            "answer": "BFS",
                            "hint": "Think in layers.",
                        }
                    ],
                    "success_criteria": "Name the data structure and search order.",
                    "next_bridge": "Return to the explanation after answering.",
                },
                "code_demo_body": {
                    "body_type": "code_demo_body",
                    "language": "cpp",
                    "scenario": "Show preorder with a minimal recursive example.",
                    "snippet": "visit(root);",
                    "line_notes": [{"line_ref": "visit(root);", "note": "Visit before recursion."}],
                    "implementation_focus": ["Visit position", "Base case"],
                    "common_bug": "Moving visit later changes the traversal.",
                    "next_bridge": "Compare the snippet with the practice card.",
                },
            }
        )
        client = GenerationAgentClient(llm_client=llm_client)

        generated_cards = asyncio.run(
            client.generate_stage_cards(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
            )
        )

        knowledge_map = next(card for card in generated_cards if card.card_type == "knowledge_map")
        self.assertEqual(knowledge_map.slot_key, "stage_1_foundation:knowledge_map")
        self.assertEqual(knowledge_map.status, "failed")
        self.assertEqual(knowledge_map.error["code"], "card_validation_failed")
        self.assertFalse(knowledge_map.body)

    def test_generation_agent_returns_failed_learning_path_placeholder_when_learning_path_body_validation_fails(self) -> None:
        client = GenerationAgentClient()

        generated_cards = asyncio.run(
            client.generate_stage_cards(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path={
                    "path_title": "Broken path",
                    "estimated_total_time": "18 minutes",
                    "current_stage_index": 1,
                    # Missing required stages field so body validation should fail.
                },
            )
        )

        learning_path = next(card for card in generated_cards if card.card_type == "learning_path")
        self.assertEqual(learning_path.slot_key, "stage_1_foundation:learning_path")
        self.assertEqual(learning_path.status, "failed")
        self.assertEqual(learning_path.error["code"], "card_validation_failed")
        self.assertFalse(learning_path.body)

    def test_generation_agent_validates_successful_cards_before_emitting_ready_resource_cards(self) -> None:
        llm_client = _RecordingLlmClient(
            responses={
                "concept_explainer_body": {
                    "body_type": "concept_explainer_body",
                    "diagnosis": {
                        "weak_point_summary": "Traversal and search are blending together.",
                        "why_this_happens": "The visit order and data structure are being remembered separately.",
                    },
                    "core_explanation": {
                        "headline": "Separate level expansion from deep-path exploration",
                        "paragraphs": ["BFS expands by layer.", "DFS commits to a path first."],
                    },
                    "key_points": ["BFS uses a queue", "DFS uses a stack", "Traversal order still matters"],
                    "common_traps": ["Treating preorder as level order"],
                    "mini_example": {
                        "prompt": "Why is level order closer to BFS?",
                        "answer": "Both expand outward one layer at a time.",
                    },
                    "next_bridge": "Use the practice card next.",
                },
                "knowledge_map_body": {
                    "body_type": "knowledge_map_body",
                    "map_title": "Traversal and search relationship map",
                    "map_mode": "concept_graph",
                    "nodes": [{"id": "bfs", "label": "BFS", "kind": "method"}],
                    "edges": [],
                    "focus_nodes": ["bfs"],
                    "reading_hint": "Track layer expansion first.",
                },
                "practice_set_body": {
                    "body_type": "practice_set_body",
                    "goal": "Differentiate BFS and DFS quickly.",
                    "difficulty": "foundation",
                    "questions": [
                        {
                            "question_id": "q_bfs_001",
                            "type": "single_answer",
                            "prompt": "Which one finds the fewest edges in an unweighted graph?",
                            "options": ["BFS", "DFS"],
                            "answer": "BFS",
                            "hint": "Think in layers.",
                        }
                    ],
                    "success_criteria": "Name the data structure and search order.",
                    "next_bridge": "Return to the explanation after answering.",
                },
                "code_demo_body": {
                    "body_type": "code_demo_body",
                    "language": "cpp",
                    "scenario": "Show preorder with a minimal recursive example.",
                    "snippet": "visit(root);",
                    "line_notes": [{"line_ref": "visit(root);", "note": "Visit before recursion."}],
                    "implementation_focus": ["Visit position", "Base case"],
                    "common_bug": "Moving visit later changes the traversal.",
                    "next_bridge": "Compare the snippet with the practice card.",
                },
            }
        )
        client = GenerationAgentClient(llm_client=llm_client)

        generated_cards = asyncio.run(
            client.generate_stage_cards(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
            )
        )

        successful_cards = [card for card in generated_cards if card.status == "ready"]
        self.assertTrue(successful_cards)
        for card in successful_cards:
            self.assertTrue(card.citations)
            self.assertTrue(card.source_snapshot_ids)
            self.assertIn("body_type", card.body)


if __name__ == "__main__":
    unittest.main()
