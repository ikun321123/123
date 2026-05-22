from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain import create_learner_profile
from app.persistence.student_profile_repository import InMemoryStudentProfileRepository


class TestStudentProfileRepository(unittest.TestCase):
    def test_upsert_and_get_latest_student_profile(self) -> None:
        repository = InMemoryStudentProfileRepository()
        learner_profile = create_learner_profile(
            major_background="Computer Science",
            learning_goal="final-exam",
            weak_topics=["graph", "tree"],
            resource_preference=["explanation", "code-demo"],
            time_budget="7_days",
        )

        repository.upsert(
            student_id="student_demo_001",
            learner_profile=learner_profile,
            source="initial_run",
        )

        stored = repository.get("student_demo_001")
        self.assertIsNotNone(stored)
        assert stored is not None
        self.assertEqual(stored["student_id"], "student_demo_001")
        self.assertEqual(
            stored["latest_profile"]["weak_topics"]["value"],
            ["graph", "tree"],
        )
        self.assertEqual(len(stored["profile_history"]), 1)
        self.assertEqual(stored["profile_history"][0]["source"], "initial_run")


if __name__ == "__main__":
    unittest.main()
