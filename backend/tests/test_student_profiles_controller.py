from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import HTTPException

from app.api.student_profiles_controller import get_student_profile
from app.domain import create_learner_profile


class _StubStudentProfileReader:
    def __init__(self, profiles: dict[str, dict[str, object]]) -> None:
        self._profiles = profiles

    async def get_student_profile(self, student_id: str) -> dict[str, object] | None:
        return self._profiles.get(student_id)


class TestStudentProfilesController(unittest.TestCase):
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
