from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain import create_learner_profile
from app.persistence.sqlite_student_profile_repository import SqliteStudentProfileRepository
from tests.test_student_profile_repository import StudentProfileRepositoryContract


class TestSqliteStudentProfileRepository(StudentProfileRepositoryContract, unittest.TestCase):
    def create_repository(self) -> SqliteStudentProfileRepository:
        if not hasattr(self, "_temp_dir"):
            self._temp_dir = tempfile.TemporaryDirectory()
            self.addCleanup(self._temp_dir.cleanup)
        return SqliteStudentProfileRepository(Path(self._temp_dir.name) / "app.db")

    def test_persists_profile_history_across_repository_instances(self) -> None:
        repository = self.create_repository()
        learner_profile = create_learner_profile(
            major_background="Computer Science",
            learning_goal="final-exam",
            weak_topics=["graph", "tree"],
            resource_preference=["explanation", "quiz"],
            time_budget="7_days",
        )

        created = repository.upsert(
            student_id="student_demo_001",
            learner_profile=learner_profile,
            source="initial_run",
        )

        reloaded_repository = self.create_repository()
        stored = reloaded_repository.get("student_demo_001")

        self.assertIsNotNone(stored)
        assert stored is not None
        self.assertEqual(stored["latest_profile"], learner_profile)
        self.assertEqual(len(stored["profile_history"]), 1)
        self.assertEqual(stored["profile_history"][0]["source"], "initial_run")
        self.assertEqual(stored["created_at"], created["created_at"])
        self.assertEqual(stored["updated_at"], created["updated_at"])

    def test_keeps_profile_history_under_concurrent_upserts(self) -> None:
        repository = self.create_repository()
        repository.upsert(
            student_id="student_demo_001",
            learner_profile=create_learner_profile(
                major_background="Computer Science",
                learning_goal="final-exam",
                weak_topics=["graph"],
                resource_preference=["explanation"],
                time_budget="7_days",
            ),
            source="initial_run",
        )

        updated_profiles = [
            create_learner_profile(
                major_background="Computer Science",
                learning_goal="final-exam",
                weak_topics=["graph", "tree"],
                resource_preference=["explanation", "quiz"],
                time_budget="7_days",
            ),
            create_learner_profile(
                major_background="Computer Science",
                learning_goal="final-exam",
                weak_topics=["graph", "sorting"],
                resource_preference=["code-demo"],
                time_budget="3_days",
            ),
        ]

        def _write(profile, source: str) -> None:
            SqliteStudentProfileRepository(Path(self._temp_dir.name) / "app.db").upsert(
                student_id="student_demo_001",
                learner_profile=profile,
                source=source,
            )

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(_write, updated_profiles[0], "feedback_refresh_a"),
                executor.submit(_write, updated_profiles[1], "feedback_refresh_b"),
            ]
            for future in futures:
                future.result()

        stored = repository.get("student_demo_001")
        self.assertIsNotNone(stored)
        assert stored is not None
        self.assertEqual(len(stored["profile_history"]), 3)
        self.assertEqual(
            {entry["source"] for entry in stored["profile_history"]},
            {"initial_run", "feedback_refresh_a", "feedback_refresh_b"},
        )
        self.assertIn(
            stored["latest_profile"]["weak_topics"]["value"],
            [["graph", "tree"], ["graph", "sorting"]],
        )
