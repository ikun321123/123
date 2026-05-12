from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import container


class TestCoreCardGeneration(unittest.TestCase):
    def test_run_generates_all_five_core_card_types(self) -> None:
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="我树和图很弱，准备期末，想补基础再刷题。",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "quiz", "code-demo", "learning-path"],
                course_scope=["tree", "graph"],
                idempotency_key="core-cards-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        run = container.run_repository.get_by_run_id(result.run_id)
        self.assertIsNotNone(run)
        assert run is not None

        stage_cards = run["cards_by_stage"]["stage_1_foundation"]
        generated_types = {card["card_type"] for card in stage_cards}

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


if __name__ == "__main__":
    unittest.main()
