from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.application.create_run_service import CreateRunService
from app.dependencies import DependencyContainer
from app.domain import create_learner_profile
from app.persistence.in_memory import InMemoryEventRepository, InMemoryRunRepository
from app.persistence.student_profile_repository import InMemoryStudentProfileRepository


class TestCreateRunStudentProfileInheritance(unittest.TestCase):
    def test_create_run_inherits_persisted_student_profile_after_restart(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "app.db"
            first = DependencyContainer(storage_mode="sqlite", sqlite_path=db_path)
            first.student_profile_repository.upsert(
                student_id="student_demo_001",
                learner_profile=create_learner_profile(
                    major_background="Electronic Information Engineering",
                    learning_goal="final-exam",
                    weak_topics=["graph"],
                    resource_preference=["code-demo"],
                    time_budget="3_days",
                ),
                source="seed",
            )

            second = DependencyContainer(storage_mode="sqlite", sqlite_path=db_path)
            result = second.create_run_service().execute(
                CreateRunCommand(
                    user_input="Need graph review",
                    student_id="student_demo_001",
                )
            )

            stored = second.run_repository.get_by_run_id(result.run_id)
            self.assertIsNotNone(stored)
            assert stored is not None
            self.assertEqual(stored["learner_profile"]["weak_topics"]["value"], ["graph"])
            profile_snapshot = second.student_profile_repository.get("student_demo_001")
            self.assertIsNotNone(profile_snapshot)
            assert profile_snapshot is not None
            self.assertEqual(len(profile_snapshot["profile_history"]), 2)
            self.assertEqual(profile_snapshot["profile_history"][-1]["source"], "create_run")

    def test_create_run_inherits_existing_student_profile(self) -> None:
        student_profile_repository = InMemoryStudentProfileRepository()
        run_repository = InMemoryRunRepository()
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
            run_repository,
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

        stored = run_repository.get_by_run_id(result.run_id)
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
        profile_snapshot = student_profile_repository.get("student_demo_002")
        self.assertIsNotNone(profile_snapshot)
        assert profile_snapshot is not None
        self.assertEqual(len(profile_snapshot["profile_history"]), 2)
        self.assertEqual(profile_snapshot["profile_history"][-1]["source"], "create_run")


if __name__ == "__main__":
    unittest.main()
