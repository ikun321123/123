from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models.learning_event import LearningEvent
from app.persistence.sqlite_learning_event_repository import SqliteLearningEventRepository


class TestSqliteLearningEventRepository(unittest.TestCase):
    def test_recent_feedback_matches_in_memory_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = SqliteLearningEventRepository(Path(tmp) / "app.db")
            for index in range(6):
                repo.append(
                    LearningEvent(
                        event_id=f"feedback_{index}",
                        run_id="run_windowed",
                        student_id="student_1",
                        event_type="resource_feedback_submitted",
                        card_id=f"feedback_card_{index}",
                        stage_id="stage_2_practice",
                        created_at=f"2026-05-23T10:0{index}:00Z",
                        payload={"helpfulness_rating": index + 1},
                    )
                )

            recent_feedback = repo.list_recent_feedback("run_windowed")

        self.assertEqual(
            [event.event_id for event in recent_feedback],
            ["feedback_1", "feedback_2", "feedback_3", "feedback_4", "feedback_5"],
        )


if __name__ == "__main__":
    unittest.main()
