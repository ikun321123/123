from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import DependencyContainer


class TestCoreCardGeneration(unittest.TestCase):
    def test_run_generates_all_five_core_card_types(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        service = container.create_run_service()
        result = service.execute(
            CreateRunCommand(
                user_input="我在树和图部分比较薄弱，想先补基础再做练习。",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "quiz", "code-demo", "learning-path"],
                course_scope=["tree", "graph"],
                idempotency_key="core-cards-test-fresh-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        run = container.run_repository.get_by_run_id(result.run_id)
        self.assertIsNotNone(run)
        assert run is not None

        self.assertEqual(run["status"], "completed")
        stage_cards = run["cards_by_stage"]["stage_1_foundation"]
        generated_types = {card["card_type"] for card in stage_cards}

        self.assertTrue(
            {
                "learning_path",
                "concept_explainer",
                "knowledge_map",
                "practice_set",
                "code_demo",
            }.issubset(generated_types)
        )
        stage_slots = run["stage_slots"]["stage_1_foundation"]
        self.assertEqual(stage_slots["concept_explainer"], "stage_1_foundation:concept_explainer")
        self.assertTrue(all(card["source_snapshot_ids"] for card in stage_cards if card["status"] == "ready"))
        self.assertTrue(all(card["citations"] for card in stage_cards if card["status"] == "ready"))
        self.assertTrue(any(card["title"] == "当前学习路径" for card in stage_cards))
        self.assertTrue(any(card["title"] == "为什么树的遍历和图的搜索容易混淆" for card in stage_cards))
        self.assertTrue(any(card["title"] == "梳理遍历与搜索之间的关系图" for card in stage_cards))
        self.assertTrue(any(card["title"] == "用代码示例固定关键区别" for card in stage_cards))

    def test_orchestrator_fallback_initial_cards_are_clean_chinese(self) -> None:
        container = DependencyContainer(storage_mode="memory")
        cards = container.orchestrator._build_initial_cards(  # type: ignore[attr-defined]
            "run_001",
            "stage_1_foundation",
            {"snapshot_id": "snapshot_test_001"},
        )

        titles = {card.title for card in cards}
        self.assertIn("当前学习路径", titles)
        self.assertIn("为什么树的遍历和图的搜索容易混淆", titles)
        self.assertIn("梳理遍历与搜索之间的关系图", titles)
        self.assertIn("用短练习区分 BFS 和 DFS", titles)
        self.assertIn("用代码示例固定关键区别", titles)

        practice_card = next(card for card in cards if card.card_type == "practice_set")
        self.assertEqual(practice_card.actions[0]["label"], "刷新这组练习")
        self.assertIn("在无权图中", practice_card.body["questions"][0]["prompt"])
        self.assertNotIn("�", practice_card.body["questions"][0]["prompt"])


if __name__ == "__main__":
    unittest.main()
