from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.dependencies import StudentProfileReaderAdapter
from app.domain import create_learner_profile
from app.persistence.student_profile_repository import InMemoryStudentProfileRepository


class TestStudentProfileReader(unittest.TestCase):
    def test_reader_returns_serialized_profile(self) -> None:
        repository = InMemoryStudentProfileRepository()
        repository.upsert(
            student_id="student_demo_003",
            learner_profile=create_learner_profile(
                major_background="Artificial Intelligence",
                learning_goal="concept-repair",
                weak_topics=["tree"],
                resource_preference=["explanation"],
                time_budget="5_days",
            ),
            source="seed_profile",
        )

        reader = StudentProfileReaderAdapter(repository)
        profile = asyncio.run(reader.get_student_profile("student_demo_003"))

        self.assertIsNotNone(profile)
        assert profile is not None
        self.assertEqual(profile["student_id"], "student_demo_003")
        self.assertEqual(
            profile["latest_profile"]["major_background"]["value"],
            "Artificial Intelligence",
        )


if __name__ == "__main__":
    unittest.main()
