from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Any, Protocol

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain import create_learner_profile
from app.persistence.student_profile_repository import InMemoryStudentProfileRepository


class StudentProfileRepositoryProtocol(Protocol):
    def get(self, student_id: str) -> dict[str, Any] | None:
        ...

    def upsert(
        self,
        *,
        student_id: str,
        learner_profile: dict[str, Any],
        source: str,
    ) -> dict[str, Any]:
        ...


class StudentProfileRepositoryContract:
    def create_repository(self) -> StudentProfileRepositoryProtocol:
        raise NotImplementedError

    def test_upsert_and_get_latest_student_profile(self) -> None:
        repository = self.create_repository()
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

    def test_upsert_persists_latest_profile_and_history(self) -> None:
        repository = self.create_repository()
        initial = create_learner_profile(
            major_background="Computer Science",
            learning_goal="final-exam",
            weak_topics=["graph"],
            resource_preference=["explanation"],
            time_budget="7_days",
        )
        updated = create_learner_profile(
            major_background="Computer Science",
            learning_goal="final-exam",
            weak_topics=["graph", "tree"],
            resource_preference=["explanation", "quiz"],
            time_budget="7_days",
        )

        repository.upsert(
            student_id="student_demo_001",
            learner_profile=initial,
            source="initial_run",
        )
        repository.upsert(
            student_id="student_demo_001",
            learner_profile=updated,
            source="feedback_refresh",
        )

        stored = repository.get("student_demo_001")
        self.assertIsNotNone(stored)
        assert stored is not None
        self.assertEqual(stored["latest_profile"]["weak_topics"]["value"], ["graph", "tree"])
        self.assertEqual(len(stored["profile_history"]), 2)
        self.assertEqual(stored["profile_history"][-1]["source"], "feedback_refresh")
        self.assertEqual(stored["profile_history"][-1]["changes"][0]["field"], "weak_topics")

class TestInMemoryStudentProfileRepository(StudentProfileRepositoryContract, unittest.TestCase):
    def create_repository(self) -> StudentProfileRepositoryProtocol:
        return InMemoryStudentProfileRepository()


if __name__ == "__main__":
    unittest.main()
