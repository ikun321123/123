from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import DependencyContainer


class TestProfileUpdatedEvent(unittest.TestCase):
    @staticmethod
    async def _wait_for_tutor_settled_event(
        container: DependencyContainer,
        run_id: str,
    ) -> dict[str, object]:
        for _ in range(50):
            events = container.event_repository.list_by_run_id(run_id)
            for event in reversed(events):
                if event.get("stage") != "tutor_stage":
                    continue
                if event["event_type"] in {"tutor_answer_ready", "run_completed", "run_failed"}:
                    return event
            await asyncio.sleep(0.01)
        raise AssertionError("Timed out waiting for tutor-stage event")

    def test_followup_emits_profile_updated_event(self) -> None:
        container = DependencyContainer()
        result = container.create_run_service().execute(
            CreateRunCommand(
                user_input="I need graph help.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["graph"],
                idempotency_key="profile-updated-event-001",
                student_id="student_profile_event_001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))
        asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="I want more code examples and only have 3 days.",
            )
        )

        events = container.event_repository.list_by_run_id(result.run_id)
        event_types = [event["event_type"] for event in events]
        self.assertIn("profile_updated", event_types)
        profile_event = next(event for event in events if event["event_type"] == "profile_updated")
        self.assertEqual(profile_event["payload"]["student_id"], "student_profile_event_001")
        self.assertIn("resource_preference", str(profile_event["payload"]["changes"]))

    def test_tutor_followup_does_not_emit_profile_updated_event(self) -> None:
        container = DependencyContainer()
        result = container.create_run_service().execute(
            CreateRunCommand(
                user_input="I need graph help.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["graph"],
                idempotency_key="profile-updated-event-tutor-001",
                student_id="student_profile_event_tutor_001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))
        run_before = container.run_repository.get_by_run_id(result.run_id)

        self.assertIsNotNone(run_before)
        assert run_before is not None
        prior_revision = run_before["generation_revision"]

        asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="Can you explain why BFS finds shortest paths in unweighted graphs?",
                mode="tutor_question",
            )
        )
        asyncio.run(self._wait_for_tutor_settled_event(container, result.run_id))

        run_after = container.run_repository.get_by_run_id(result.run_id)
        events = container.event_repository.list_by_run_id(result.run_id)
        tutor_events = [
            event
            for event in events
            if event.get("stage") == "tutor_stage"
            or event.get("payload", {}).get("mode") == "tutor_question"
        ]
        tutor_event_types = [event["event_type"] for event in tutor_events]

        self.assertIsNotNone(run_after)
        assert run_after is not None
        self.assertEqual(run_after["generation_revision"], prior_revision)
        self.assertNotIn("profile_updated", tutor_event_types)


if __name__ == "__main__":
    unittest.main()
