from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import DependencyContainer


class TestFollowupQualityGate(unittest.TestCase):
    def test_followup_cannot_bypass_quality_gate_before_completion(self) -> None:
        container = DependencyContainer()
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="I need a study pack for trees and graphs.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "quiz"],
                course_scope=["tree", "graph"],
                idempotency_key="followup-quality-gate-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        run_before = container.run_repository.get_model_by_run_id(result.run_id)
        assert run_before is not None
        broken_cards = []
        for card in run_before.cards_by_stage[run_before.current_stage]:
            card_copy = card.to_dict()
            if card_copy["card_type"] == "practice_set":
                card_copy["citations"] = []
            broken_cards.append(card_copy)
        run_before.set_cards_for_stage(run_before.current_stage, broken_cards)
        container.run_repository.save(run_before)

        asyncio.run(
            container.orchestrator.regenerate_stage_from_followup(
                result.run_id,
                message="Focus on binary tree traversal first and add harder practice next.",
            )
        )

        updated_run = container.run_repository.get_by_run_id(result.run_id)
        events = container.event_repository.list_by_run_id(result.run_id)

        self.assertIsNotNone(updated_run)
        assert updated_run is not None
        self.assertEqual(updated_run["status"], "failed")
        self.assertEqual(events[-1]["event_type"], "run_failed")
        self.assertIn("citations", events[-1]["payload"]["message"])
        self.assertEqual(updated_run["sidebar_summary"]["latest_key_events"][-1], "质量校验未通过")


if __name__ == "__main__":
    unittest.main()
