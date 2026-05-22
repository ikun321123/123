from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import DependencyContainer


class TestFollowupProfileHistory(unittest.TestCase):
    def test_followup_updates_student_profile_history(self) -> None:
        container = DependencyContainer()
        result = container.create_run_service().execute(
            CreateRunCommand(
                user_input="I need graph help.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["graph"],
                idempotency_key="followup-profile-history-001",
                student_id="student_phase3_001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))
        asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="I want more code examples and I only have 3 days.",
            )
        )

        stored = container.student_profile_repository.get("student_phase3_001")
        self.assertIsNotNone(stored)
        assert stored is not None
        self.assertGreaterEqual(len(stored["profile_history"]), 2)
        self.assertEqual(
            stored["latest_profile"]["resource_preference"]["value"],
            ["code-demo"],
        )
        self.assertEqual(
            stored["latest_profile"]["time_budget"]["value"],
            "3_days",
        )


if __name__ == "__main__":
    unittest.main()
