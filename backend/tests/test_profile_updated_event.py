from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import DependencyContainer


class TestProfileUpdatedEvent(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
