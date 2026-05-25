from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import DependencyContainer


class TestOrchestratorGenerationDelegation(unittest.TestCase):
    def test_generated_cards_use_snapshot_backed_citations(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="我树和图都比较薄弱，正在准备期末复习。",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "quiz", "code-demo", "learning-path"],
                course_scope=["tree", "graph"],
                idempotency_key="generation-delegation-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        run = container.run_repository.get_by_run_id(result.run_id)
        self.assertIsNotNone(run)
        assert run is not None

        snapshot_unit_ids = set(run["retrieval_snapshot_summary"]["unit_ids"])
        stage_cards = run["cards_by_stage"]["stage_1_foundation"]

        self.assertTrue(stage_cards)
        self.assertTrue(
            any(
                citation["unit_id"] in snapshot_unit_ids
                for card in stage_cards
                for citation in card["citations"]
            )
        )


if __name__ == "__main__":
    unittest.main()
