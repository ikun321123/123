from __future__ import annotations

import sys
import unittest
from pathlib import Path

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests.fixture_loader import load_fixture
from app.domain.models.llm_schemas import SCHEMA_REGISTRY, get_schema_model, validate_schema_payload


class TestLlmSchemas(unittest.TestCase):
    def test_schema_registry_contains_expected_schema_names(self) -> None:
        self.assertEqual(
            set(SCHEMA_REGISTRY),
            {
                "learning_path",
                "learning_path_body",
                "concept_explainer_body",
                "knowledge_map_body",
                "practice_set_body",
                "code_demo_body",
                "extension_reading_body",
                "project_brief_body",
                "media_asset_body",
            },
        )

    def test_learning_path_schema_accepts_planning_payload_without_body_type(self) -> None:
        normalized = validate_schema_payload(
            "learning_path",
            {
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
            },
        )
        self.assertEqual(normalized["stages"][0]["stage_id"], "stage_1_foundation")

    def test_learning_path_schema_rejects_body_only_metadata(self) -> None:
        with self.assertRaises(ValidationError):
            validate_schema_payload(
                "learning_path",
                {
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
                    "refresh_count": 1,
                },
            )

    def test_learning_path_body_schema_accepts_card_body_payload(self) -> None:
        normalized = validate_schema_payload(
            "learning_path_body",
            {
                "body_type": "learning_path_body",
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
                "first_action": "Read the explanation card first.",
                "why_this_order": "Conceptual confusion is the current bottleneck.",
            },
        )
        self.assertEqual(normalized["body_type"], "learning_path_body")
        self.assertEqual(normalized["first_action"], "Read the explanation card first.")

    def test_learning_path_body_requires_body_type(self) -> None:
        with self.assertRaises(ValidationError):
            validate_schema_payload(
                "learning_path_body",
                {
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
                    "first_action": "Read the explanation card first.",
                    "why_this_order": "Conceptual confusion is the current bottleneck.",
                },
            )

    def test_concept_explainer_body_validation_rejects_missing_fields(self) -> None:
        with self.assertRaises(ValidationError):
            validate_schema_payload(
                "concept_explainer_body",
                {
                    "body_type": "concept_explainer_body",
                    "diagnosis": {},
                },
            )

    def test_knowledge_map_body_normalizes_from_edges(self) -> None:
        normalized = validate_schema_payload(
            "knowledge_map_body",
            {
                "body_type": "knowledge_map_body",
                "map_title": "Traversal and search relationship map",
                "map_mode": "concept_graph",
                "nodes": [
                    {"id": "bfs", "label": "BFS", "kind": "method"},
                    {"id": "queue", "label": "Queue", "kind": "structure"},
                ],
                "edges": [
                    {"from": "bfs", "to": "queue", "label": "uses"},
                ],
                "focus_nodes": ["bfs"],
                "reading_hint": "Focus on layer expansion.",
            },
        )
        self.assertEqual(normalized["edges"][0]["from"], "bfs")
        self.assertNotIn("from_", normalized["edges"][0])

    def test_practice_set_body_allows_refresh_metadata(self) -> None:
        normalized = validate_schema_payload(
            "practice_set_body",
            {
                "body_type": "practice_set_body",
                "goal": "Check the distinction.",
                "difficulty": "foundation",
                "questions": [
                    {
                        "question_id": "q_001",
                        "type": "single_answer",
                        "prompt": "Which search expands in layers?",
                        "options": ["BFS", "DFS"],
                        "answer": "BFS",
                        "hint": "Think queue.",
                    }
                ],
                "success_criteria": "Explain structure and order.",
                "next_bridge": "Revisit the main distinction.",
                "refresh_count": 1,
                "refreshed_at": "2026-05-19T00:00:00+00:00",
                "refresh_note": "Refresh 1 complete.",
                "followup_message": "Focus on binary trees first.",
                "followup_updated_at": "2026-05-19T00:05:00+00:00",
            },
        )
        self.assertEqual(normalized["refresh_count"], 1)
        self.assertEqual(normalized["followup_message"], "Focus on binary trees first.")

    def test_fixture_outputs_validate_across_all_schema_families(self) -> None:
        fixtures = {
            "learning_path": ("model_outputs", "learning_path_valid.json"),
            "learning_path_body": ("model_outputs", "learning_path_body_valid.json"),
            "concept_explainer_body": ("model_outputs", "concept_explainer_valid.json"),
            "knowledge_map_body": ("model_outputs", "knowledge_map_valid.json"),
            "practice_set_body": ("model_outputs", "practice_set_valid.json"),
            "code_demo_body": ("model_outputs", "code_demo_valid.json"),
            "extension_reading_body": ("model_outputs", "extension_reading_valid.json"),
            "project_brief_body": ("model_outputs", "project_brief_valid.json"),
            "media_asset_body": ("model_outputs", "media_asset_valid.json"),
        }

        for schema_name, fixture_path in fixtures.items():
            payload = load_fixture(*fixture_path)
            normalized = validate_schema_payload(schema_name, payload)
            if schema_name == "learning_path":
                self.assertNotIn("body_type", normalized)
                self.assertEqual(normalized["path_title"], payload["path_title"])
            else:
                self.assertEqual(normalized["body_type"], payload["body_type"])
                self.assertEqual(normalized["body_type"], schema_name)

    def test_failed_card_fixture_is_not_valid_for_success_body_schema(self) -> None:
        with self.assertRaises(ValidationError):
            validate_schema_payload(
                "knowledge_map_body",
                load_fixture("model_outputs", "knowledge_map_failed.json"),
            )
