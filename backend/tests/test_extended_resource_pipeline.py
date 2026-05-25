from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import container


class TestExtendedResourcePipeline(unittest.TestCase):
    def test_run_emits_extended_competition_resource_cards(self) -> None:
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="我在树和图部分比较薄弱，除了讲解和练习，还想要拓展阅读和小项目。",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "quiz", "code-demo", "learning-path"],
                course_scope=["tree", "graph"],
                idempotency_key="extended-pipeline-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        run = container.run_repository.get_by_run_id(result.run_id)
        self.assertIsNotNone(run)
        assert run is not None

        self.assertEqual(run["status"], "completed")
        stage_cards = run["cards_by_stage"]["stage_1_foundation"]
        card_types = {card["card_type"] for card in stage_cards}

        self.assertTrue(
            {
                "extension_reading",
                "project_brief",
                "media_asset",
            }.issubset(card_types)
        )
        self.assertTrue(
            any(card["status"] == "failed" for card in stage_cards)
            or all(card["status"] == "ready" for card in stage_cards)
        )
        self.assertTrue(all(card["slot_key"] == f"stage_1_foundation:{card['card_type']}" for card in stage_cards))
        self.assertTrue(any(card["title"] == "拓展阅读" for card in stage_cards))
        self.assertTrue(any(card["title"] == "微型实践项目" for card in stage_cards))
        self.assertTrue(any(card["title"] == "多模态讲解脚本" for card in stage_cards))


if __name__ == "__main__":
    unittest.main()
