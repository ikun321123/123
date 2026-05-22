from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.application.create_run_service import CreateRunService
from app.domain.factories.run_factory import build_pending_run
from app.persistence.in_memory import InMemoryEventRepository, InMemoryRunRepository


class TestLearnerProfileShape(unittest.TestCase):
    def test_create_run_seeds_six_dimension_profile_shape(self) -> None:
        service = CreateRunService(InMemoryRunRepository(), InMemoryEventRepository())

        result = service.execute(
            CreateRunCommand(
                user_input="I am in computer science and want focused graph practice.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "code-demo"],
                course_scope=["graph", "tree"],
                idempotency_key="profile-shape-001",
            )
        )

        stored = service._run_repository.get_by_run_id(result.run_id)  # type: ignore[attr-defined]
        self.assertIsNotNone(stored)
        assert stored is not None

        learner_profile = stored["learner_profile"]
        expected_keys = {
            "major_background",
            "learning_goal",
            "knowledge_foundation",
            "weak_topics",
            "cognitive_style",
            "resource_preference",
            "time_budget",
            "last_updated_at",
        }
        self.assertTrue(expected_keys.issubset(set(learner_profile.keys())))
        self.assertEqual(learner_profile["learning_goal"]["value"], "final-exam")
        self.assertEqual(learner_profile["weak_topics"]["value"], ["graph", "tree"])
        self.assertEqual(
            learner_profile["resource_preference"]["value"],
            ["explanation", "code-demo"],
        )

    def test_build_pending_run_preserves_agent_compatible_profile_lists(self) -> None:
        run = build_pending_run(
            user_input="Need a study plan for trees and graphs.",
            goal_type="final-exam",
            time_budget="3_days",
            preferred_resource_style=["quiz", "code-demo"],
            course_scope=["tree", "graph"],
            idempotency_key="profile-shape-002",
        )

        learner_profile = run.to_dict()["learner_profile"]

        self.assertEqual(learner_profile["weak_topics"]["value"], ["tree", "graph"])
        self.assertEqual(learner_profile["resource_preference"]["value"], ["quiz", "code-demo"])
        self.assertEqual(learner_profile["time_budget"]["value"], "3_days")


if __name__ == "__main__":
    unittest.main()
