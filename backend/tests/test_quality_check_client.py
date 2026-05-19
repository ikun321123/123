from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models import Run
from app.integrations.quality_check_client import QualityCheckClient


class TestQualityCheckClient(unittest.TestCase):
    def setUp(self) -> None:
        self.client = QualityCheckClient()

    def test_quality_check_rejects_missing_required_core_cards(self) -> None:
        run = Run.from_mapping(
            {
                "run_id": "run_001",
                "status": "streaming",
                "current_stage": "stage_1_foundation",
                "retrieval_snapshot_summary": {
                    "snapshot_id": "snapshot_001",
                    "knowledge_version": "2026-05-09.1",
                    "unit_count": 1,
                },
                "learning_path": {"path_title": "Path", "estimated_total_time": "18 minutes", "current_stage_index": 1, "stages": []},
                "cards_by_stage": {
                    "stage_1_foundation": [
                        {
                            "card_id": "card_1",
                            "run_id": "run_001",
                            "stage_id": "stage_1_foundation",
                            "card_type": "learning_path",
                            "slot_key": "stage_1_foundation:learning_path",
                            "title": "Path",
                            "status": "ready",
                            "citations": [{"unit_id": "u1", "version": "v1", "label": "label", "reason": "reason"}],
                            "source_snapshot_ids": ["snapshot_001"],
                            "body": {"body_type": "learning_path_body", "path_title": "Path", "estimated_total_time": "18 minutes", "current_stage_index": 1, "stages": []},
                        }
                    ]
                },
                "stage_slots": {"stage_1_foundation": {"learning_path": "stage_1_foundation:learning_path"}},
            }
        )

        with self.assertRaisesRegex(ValueError, "missing required core slots"):
            self.client.validate_run_completion(run)

    def test_quality_check_rejects_empty_citations_and_missing_snapshot_ids(self) -> None:
        run = Run.from_mapping(
            {
                "run_id": "run_001",
                "status": "streaming",
                "current_stage": "stage_1_foundation",
                "retrieval_snapshot_summary": {
                    "snapshot_id": "snapshot_001",
                    "knowledge_version": "2026-05-09.1",
                    "unit_count": 1,
                },
                "learning_path": {"path_title": "Path", "estimated_total_time": "18 minutes", "current_stage_index": 1, "stages": []},
                "cards_by_stage": {
                    "stage_1_foundation": [
                        {
                            "card_id": f"card_{card_type}",
                            "run_id": "run_001",
                            "stage_id": "stage_1_foundation",
                            "card_type": card_type,
                            "slot_key": f"stage_1_foundation:{card_type}",
                            "title": card_type,
                            "status": "ready",
                            "citations": [],
                            "source_snapshot_ids": [],
                            "body": {"body_type": body_type},
                        }
                        for card_type, body_type in (
                            ("learning_path", "learning_path_body"),
                            ("concept_explainer", "concept_explainer_body"),
                            ("knowledge_map", "knowledge_map_body"),
                            ("practice_set", "practice_set_body"),
                            ("code_demo", "code_demo_body"),
                        )
                    ]
                },
                "stage_slots": {
                    "stage_1_foundation": {
                        "learning_path": "stage_1_foundation:learning_path",
                        "concept_explainer": "stage_1_foundation:concept_explainer",
                        "knowledge_map": "stage_1_foundation:knowledge_map",
                        "practice_set": "stage_1_foundation:practice_set",
                        "code_demo": "stage_1_foundation:code_demo",
                    }
                },
            }
        )

        with self.assertRaisesRegex(ValueError, "citations"):
            self.client.validate_run_completion(run)

    def test_quality_check_rejects_non_terminal_required_core_slot(self) -> None:
        run = Run.from_mapping(
            {
                "run_id": "run_001",
                "status": "streaming",
                "current_stage": "stage_1_foundation",
                "retrieval_snapshot_summary": {
                    "snapshot_id": "snapshot_001",
                    "knowledge_version": "2026-05-09.1",
                    "unit_count": 1,
                },
                "learning_path": {"path_title": "Path", "estimated_total_time": "18 minutes", "current_stage_index": 1, "stages": []},
                "cards_by_stage": {
                    "stage_1_foundation": [
                        {
                            "card_id": f"card_{card_type}",
                            "run_id": "run_001",
                            "stage_id": "stage_1_foundation",
                            "card_type": card_type,
                            "slot_key": f"stage_1_foundation:{card_type}",
                            "title": card_type,
                            "status": "ready" if card_type != "practice_set" else "streaming",
                            "citations": [{"unit_id": "u1", "version": "v1", "label": "label", "reason": "reason"}],
                            "source_snapshot_ids": ["snapshot_001"],
                            "body": {"body_type": body_type},
                        }
                        for card_type, body_type in (
                            ("learning_path", "learning_path_body"),
                            ("concept_explainer", "concept_explainer_body"),
                            ("knowledge_map", "knowledge_map_body"),
                            ("practice_set", "practice_set_body"),
                            ("code_demo", "code_demo_body"),
                        )
                    ]
                },
                "stage_slots": {
                    "stage_1_foundation": {
                        "learning_path": "stage_1_foundation:learning_path",
                        "concept_explainer": "stage_1_foundation:concept_explainer",
                        "knowledge_map": "stage_1_foundation:knowledge_map",
                        "practice_set": "stage_1_foundation:practice_set",
                        "code_demo": "stage_1_foundation:code_demo",
                    }
                },
            }
        )

        with self.assertRaisesRegex(ValueError, "terminal"):
            self.client.validate_run_completion(run)


if __name__ == "__main__":
    unittest.main()
