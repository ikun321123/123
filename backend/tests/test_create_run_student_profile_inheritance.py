from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.application.create_run_service import CreateRunService
from app.domain import create_learner_profile
from app.persistence.in_memory import InMemoryEventRepository, InMemoryRunRepository
from app.persistence.student_profile_repository import InMemoryStudentProfileRepository


class TestCreateRunStudentProfileInheritance(unittest.TestCase):
    def test_create_run_inherits_existing_student_profile(self) -> None:
        student_profile_repository = InMemoryStudentProfileRepository()
        student_profile_repository.upsert(
            student_id="student_demo_002",
            learner_profile=create_learner_profile(
                major_background="Electronic Information Engineering",
                learning_goal="final-exam",
                weak_topics=["graph"],
                resource_preference=["code-demo"],
                time_budget="3_days",
            ),
            source="seed_profile",
        )

        service = CreateRunService(
            InMemoryRunRepository(),
            InMemoryEventRepository(),
            student_profile_repository=student_profile_repository,
        )

        result = service.execute(
            CreateRunCommand(
                user_input="I need a graph review pack.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["tree"],
                idempotency_key="student-profile-inherit-001",
                student_id="student_demo_002",
            )
        )

        stored = service._run_repository.get_by_run_id(result.run_id)  # type: ignore[attr-defined]
        self.assertIsNotNone(stored)
        assert stored is not None
        self.assertEqual(stored["student_id"], "student_demo_002")
        self.assertEqual(
            stored["learner_profile"]["major_background"]["value"],
            "Electronic Information Engineering",
        )
        self.assertEqual(
            stored["learner_profile"]["resource_preference"]["value"],
            ["code-demo"],
        )
        self.assertEqual(
            stored["learner_profile"]["weak_topics"]["value"],
            ["graph"],
        )


if __name__ == "__main__":
    unittest.main()
