from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import DependencyContainer


class TestTutorCardAutorouting(unittest.TestCase):
    @staticmethod
    async def _wait_for_event(
        container: DependencyContainer,
        run_id: str,
        event_type: str,
        *,
        stage: str | None = None,
    ) -> dict[str, object]:
        for _ in range(50):
            events = container.event_repository.list_by_run_id(run_id)
            for event in reversed(events):
                if event["event_type"] != event_type:
                    continue
                if stage is not None and event.get("stage") != stage:
                    continue
                return event
            await asyncio.sleep(0.01)
        raise AssertionError(f"Timed out waiting for {event_type}")

    def test_tutor_question_can_autoroute_to_practice_set_only(self) -> None:
        container = DependencyContainer()
        result = container.create_run_service().execute(
            CreateRunCommand(
                user_input="Help me learn graphs.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["graph"],
                idempotency_key="tutor-practice-route-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))
        run_before = container.run_repository.get_by_run_id(result.run_id)

        self.assertIsNotNone(run_before)
        assert run_before is not None

        response = asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="Give me a short practice set to check whether I really understand BFS vs DFS.",
                mode="tutor_question",
            )
        )
        tutor_ready_event = asyncio.run(
            self._wait_for_event(container, result.run_id, "tutor_answer_ready", stage="tutor_stage")
        )

        run_after = container.run_repository.get_by_run_id(result.run_id)
        events = container.event_repository.list_by_run_id(result.run_id)
        card_events = [
            event
            for event in events
            if event["event_type"] == "card_ready"
            and event["stage"] == "tutor_stage"
        ]

        self.assertEqual(response["status"], "accepted")
        self.assertIsNotNone(run_after)
        assert run_after is not None
        self.assertEqual(run_after["generation_revision"], run_before["generation_revision"])
        self.assertEqual(tutor_ready_event["payload"]["current_stage"], run_after["current_stage"])
        self.assertEqual(tutor_ready_event["payload"]["triggered_cards"], ["practice_set"])
        self.assertIn("已根据你的追问生成辅导回答", tutor_ready_event["payload"]["message"])
        self.assertGreaterEqual(len(card_events), 1)
        self.assertEqual(card_events[-1]["payload"]["card"]["card_type"], "practice_set")
        self.assertEqual(card_events[-1]["payload"]["message"], "辅导请求对应的卡片已准备完成。")
        refreshed_stage_cards = run_after["cards_by_stage"][run_after["current_stage"]]
        self.assertTrue(
            any(card["card_type"] == "practice_set" for card in refreshed_stage_cards)
        )

    def test_tutor_question_can_autoroute_to_knowledge_map_only(self) -> None:
        container = DependencyContainer()
        result = container.create_run_service().execute(
            CreateRunCommand(
                user_input="Help me learn trees.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["tree"],
                idempotency_key="tutor-map-route-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        response = asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="Show me a concept map for how level-order, preorder, BFS, and DFS relate.",
                mode="tutor_question",
            )
        )
        tutor_ready_event = asyncio.run(
            self._wait_for_event(container, result.run_id, "tutor_answer_ready", stage="tutor_stage")
        )

        events = container.event_repository.list_by_run_id(result.run_id)
        card_events = [
            event
            for event in events
            if event["event_type"] == "card_ready"
            and event["stage"] == "tutor_stage"
        ]

        self.assertEqual(response["status"], "accepted")
        self.assertEqual(tutor_ready_event["payload"]["triggered_cards"], ["knowledge_map"])
        self.assertGreaterEqual(len(card_events), 1)
        self.assertEqual(card_events[-1]["payload"]["card"]["card_type"], "knowledge_map")

    def test_tutor_question_does_not_autoroute_other_card_types(self) -> None:
        container = DependencyContainer()
        result = container.create_run_service().execute(
            CreateRunCommand(
                user_input="Help me learn trees and graphs.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["tree", "graph"],
                idempotency_key="tutor-no-other-cards-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))

        response = asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="Can you show me a code demo instead?",
                mode="tutor_question",
            )
        )
        tutor_ready_event = asyncio.run(
            self._wait_for_event(container, result.run_id, "tutor_answer_ready", stage="tutor_stage")
        )

        events = container.event_repository.list_by_run_id(result.run_id)
        later_events = events[events.index(tutor_ready_event) :]
        tutor_card_events = [
            event
            for event in later_events
            if event["event_type"] == "card_ready"
            and event["stage"] == "tutor_stage"
        ]

        self.assertEqual(response["status"], "accepted")
        self.assertEqual(tutor_ready_event["payload"]["triggered_cards"], [])
        self.assertEqual(tutor_card_events, [])

    def test_tutor_question_generic_check_my_reasoning_does_not_autoroute(self) -> None:
        container = DependencyContainer()
        result = container.create_run_service().execute(
            CreateRunCommand(
                user_input="Help me learn graphs.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["graph"],
                idempotency_key="tutor-generic-check-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))
        response = asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="Can you check my reasoning about BFS versus DFS?",
                mode="tutor_question",
            )
        )
        tutor_ready_event = asyncio.run(
            self._wait_for_event(container, result.run_id, "tutor_answer_ready", stage="tutor_stage")
        )

        self.assertEqual(response["status"], "accepted")
        self.assertEqual(tutor_ready_event["payload"]["triggered_cards"], [])

    def test_tutor_question_generic_map_word_does_not_autoroute(self) -> None:
        container = DependencyContainer()
        result = container.create_run_service().execute(
            CreateRunCommand(
                user_input="Help me learn trees.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["tree"],
                idempotency_key="tutor-generic-map-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))
        response = asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="Can you help me map this idea to the earlier explanation?",
                mode="tutor_question",
            )
        )
        tutor_ready_event = asyncio.run(
            self._wait_for_event(container, result.run_id, "tutor_answer_ready", stage="tutor_stage")
        )

        self.assertEqual(response["status"], "accepted")
        self.assertEqual(tutor_ready_event["payload"]["triggered_cards"], [])


if __name__ == "__main__":
    unittest.main()
