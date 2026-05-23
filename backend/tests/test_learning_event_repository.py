from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models.learning_event import LearningEvent
from app.persistence.learning_event_repository import LearningEventRepository


class TestLearningEventRepository(unittest.TestCase):
    def test_append_and_list_by_run_returns_learning_events_in_order(self) -> None:
        repository = LearningEventRepository()

        first = repository.append(
            LearningEvent(
                event_id="event_practice_1",
                run_id="run_1",
                student_id="student_1",
                event_type="practice_answer_submitted",
                card_id="card_practice_1",
                stage_id="stage_2_practice",
                created_at="2026-05-23T09:00:00Z",
                payload={"is_correct": True},
            )
        )
        second = repository.append(
            LearningEvent(
                event_id="event_feedback_1",
                run_id="run_1",
                student_id="student_1",
                event_type="resource_feedback_submitted",
                card_id="card_feedback_1",
                stage_id="stage_2_practice",
                created_at="2026-05-23T09:01:00Z",
                payload={"resource_type": "concept_explainer"},
            )
        )

        self.assertEqual(first.event_id, "event_practice_1")
        self.assertEqual(second.event_id, "event_feedback_1")

        events = repository.list_by_run("run_1")

        self.assertEqual([event.event_id for event in events], ["event_practice_1", "event_feedback_1"])
        self.assertEqual(events[0].payload["is_correct"], True)
        self.assertEqual(events[1].payload["resource_type"], "concept_explainer")

    def test_recent_windows_filter_by_type_and_limit_to_five(self) -> None:
        repository = LearningEventRepository()

        for index in range(7):
            repository.append(
                LearningEvent(
                    event_id=f"practice_{index}",
                    run_id="run_windowed",
                    student_id="student_1",
                    event_type="practice_answer_submitted",
                    card_id=f"practice_card_{index}",
                    stage_id="stage_2_practice",
                    created_at=f"2026-05-23T09:0{index}:00Z",
                    payload={"is_correct": index % 2 == 0},
                )
            )

        for index in range(6):
            repository.append(
                LearningEvent(
                    event_id=f"feedback_{index}",
                    run_id="run_windowed",
                    student_id="student_1",
                    event_type="resource_feedback_submitted",
                    card_id=f"feedback_card_{index}",
                    stage_id="stage_2_practice",
                    created_at=f"2026-05-23T10:0{index}:00Z",
                    payload={
                        "resource_type": "concept_explainer" if index % 2 == 0 else "practice_set",
                        "helpfulness_rating": index + 1,
                    },
                )
            )

        recent_practice = repository.list_recent_practice("run_windowed")
        recent_feedback = repository.list_recent_feedback("run_windowed")

        self.assertEqual([event.event_id for event in recent_practice], ["practice_2", "practice_3", "practice_4", "practice_5", "practice_6"])
        self.assertEqual([event.event_id for event in recent_feedback], ["feedback_1", "feedback_2", "feedback_3", "feedback_4", "feedback_5"])

    def test_learning_event_model_round_trips_revised_spec_fields(self) -> None:
        practice_event = LearningEvent(
            event_id="event_practice_1",
            run_id="run_1",
            student_id="student_1",
            event_type="practice_answer_submitted",
            card_id="card_practice_1",
            stage_id="stage_2_practice",
            created_at="2026-05-23T09:00:00Z",
            payload={
                "is_correct": True,
                "difficulty_rating": 3,
                "want_more_like_this": False,
            },
        )
        stored = practice_event.to_dict()

        self.assertEqual(stored["event_type"], "practice_answer_submitted")
        self.assertEqual(stored["payload"]["is_correct"], True)
        self.assertEqual(stored["payload"]["difficulty_rating"], 3)
        self.assertEqual(stored["payload"]["want_more_like_this"], False)

    def test_learning_event_from_mapping_uses_spec_feedback_payload_names(self) -> None:
        feedback_event = LearningEvent.from_mapping(
            {
                "event_id": "event_feedback_1",
                "run_id": "run_1",
                "student_id": "student_1",
                "event_type": "resource_feedback_submitted",
                "card_id": "card_feedback_1",
                "stage_id": "stage_2_practice",
                "created_at": "2026-05-23T09:01:00Z",
                "payload": {
                    "resource_type": "concept_explainer",
                    "helpfulness_rating": 4,
                    "difficulty_rating": 2,
                    "want_more_like_this": True,
                },
            }
        )

        self.assertEqual(feedback_event.event_type, "resource_feedback_submitted")
        self.assertEqual(feedback_event.payload["resource_type"], "concept_explainer")
        self.assertEqual(feedback_event.payload["helpfulness_rating"], 4)
        self.assertEqual(feedback_event.payload["want_more_like_this"], True)


if __name__ == "__main__":
    unittest.main()
