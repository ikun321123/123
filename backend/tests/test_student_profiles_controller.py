from __future__ import annotations

import asyncio
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.student_profiles_controller import get_student_profile
from app.dependencies import DependencyContainer
from app.domain import create_learner_profile
from app.main import create_app


class _StubStudentProfileReader:
    def __init__(self, profiles: dict[str, dict[str, object]]) -> None:
        self._profiles = profiles

    async def get_student_profile(self, student_id: str) -> dict[str, object] | None:
        return self._profiles.get(student_id)


class TestStudentProfilesController(unittest.TestCase):
    def test_student_profile_survives_new_container_with_sqlite_client(self) -> None:
        import app.main as main_module

        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "app.db"
            first = DependencyContainer(storage_mode="sqlite", sqlite_path=db_path)
            first.student_profile_repository.upsert(
                student_id="student_demo_001",
                learner_profile=create_learner_profile(
                    major_background="Computer Science",
                    learning_goal="final-exam",
                    weak_topics=["graph"],
                    resource_preference=["explanation"],
                    time_budget="7_days",
                ),
                source="seed",
            )

            second = DependencyContainer(storage_mode="sqlite", sqlite_path=db_path)
            stored = second.student_profile_repository.get("student_demo_001")

            self.assertIsNotNone(stored)
            assert stored is not None
            self.assertEqual(stored["latest_profile"]["weak_topics"]["value"], ["graph"])

            original_container = main_module.container
            main_module.container = second  # type: ignore[assignment]
            try:
                with TestClient(create_app()) as client:
                    response = client.get("/api/student-profiles/student_demo_001")
            finally:
                main_module.container = original_container

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["latest_profile"]["weak_topics"]["value"], ["graph"])

    def test_get_student_profile_returns_serialized_profile(self) -> None:
        response = asyncio.run(
            get_student_profile(
                "student_demo_004",
                reader=_StubStudentProfileReader(
                    {
                        "student_demo_004": {
                            "student_id": "student_demo_004",
                            "latest_profile": create_learner_profile(
                                major_background="Computer Science",
                                learning_goal="final-exam",
                                weak_topics=["tree"],
                                resource_preference=["explanation"],
                                time_budget="7_days",
                            ),
                            "profile_history": [],
                            "created_at": "2026-05-22T00:00:00Z",
                            "updated_at": "2026-05-22T00:00:00Z",
                        }
                    }
                ),
            )
        )

        self.assertEqual(response.student_id, "student_demo_004")
        self.assertEqual(
            response.latest_profile["major_background"]["value"],
            "Computer Science",
        )

    def test_get_student_profile_returns_404_when_missing(self) -> None:
        with self.assertRaises(HTTPException) as context:
            asyncio.run(
                get_student_profile(
                    "student_missing_001",
                    reader=_StubStudentProfileReader({}),
                )
            )

        self.assertEqual(context.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
