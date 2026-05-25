from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.update_learner_profile_service import UpdateLearnerProfileService
from app.domain import create_learner_profile


class TestProfileUpdateService(unittest.TestCase):
    def test_service_updates_resource_preference_from_followup(self) -> None:
        service = UpdateLearnerProfileService()
        learner_profile = create_learner_profile(
            major_background="Computer Science",
            learning_goal="final-exam",
            weak_topics=["tree", "graph"],
            resource_preference=["explanation"],
            time_budget="7_days",
        )

        updated = service.apply_followup(
            learner_profile,
            "I want more code examples and less pure explanation.",
        )

        self.assertEqual(
            updated["resource_preference"]["value"],
            ["code-demo"],
        )
        self.assertEqual(
            updated["resource_preference"]["evidence"],
            "Followup requested more code-focused material.",
        )

    def test_service_updates_resource_preference_from_chinese_followup(self) -> None:
        service = UpdateLearnerProfileService()
        learner_profile = create_learner_profile(
            major_background="Computer Science",
            learning_goal="final-exam",
            weak_topics=["tree", "graph"],
            resource_preference=["explanation"],
            time_budget="7_days",
        )

        updated = service.apply_followup(
            learner_profile,
            "我想要更多代码示例，少一点纯讲解内容。",
        )

        self.assertEqual(updated["resource_preference"]["value"], ["code-demo"])

    def test_service_updates_weak_topics_and_time_budget(self) -> None:
        service = UpdateLearnerProfileService()
        learner_profile = create_learner_profile(
            major_background="Computer Science",
            learning_goal="final-exam",
            weak_topics=["tree"],
            resource_preference=["explanation"],
            time_budget="7_days",
        )

        updated = service.apply_followup(
            learner_profile,
            "Graphs are weaker for me, and I only have 3 days left.",
        )

        self.assertEqual(updated["weak_topics"]["value"], ["graph"])
        self.assertEqual(updated["time_budget"]["value"], "3_days")

    def test_service_updates_weak_topics_and_time_budget_from_chinese_followup(self) -> None:
        service = UpdateLearnerProfileService()
        learner_profile = create_learner_profile(
            major_background="Computer Science",
            learning_goal="final-exam",
            weak_topics=["tree"],
            resource_preference=["explanation"],
            time_budget="7_days",
        )

        updated = service.apply_followup(
            learner_profile,
            "图还是我的薄弱点，而且我现在只剩 3 天了。",
        )

        self.assertEqual(updated["weak_topics"]["value"], ["graph"])
        self.assertEqual(updated["time_budget"]["value"], "3_days")


if __name__ == "__main__":
    unittest.main()
