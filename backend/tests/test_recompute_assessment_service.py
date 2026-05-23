from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.recompute_assessment_service import RecomputeAssessmentService
from app.application.record_practice_attempt_service import RecordPracticeAttemptService
from app.application.record_resource_feedback_service import RecordResourceFeedbackService
from app.domain import create_learner_profile
from app.domain.models.assessment import AssessmentSummary
from app.domain.models.learning_event import LearningEvent
from app.domain.models.run import Run
from app.integrations.assessment_diagnosis_client import AssessmentDiagnosisClient
from app.persistence.learning_event_repository import LearningEventRepository
from app.persistence.in_memory import InMemoryRunRepository
from app.persistence.student_profile_repository import InMemoryStudentProfileRepository


class TestRecomputeAssessmentService(unittest.TestCase):
    def test_run_repository_round_trips_assessment_summary(self) -> None:
        repository = InMemoryRunRepository()
        run = Run(
            run_id="run_assessment",
            status="completed",
            current_stage="stage_3_output",
            assessment_summary=AssessmentSummary(
                knowledge_mastery=0.72,
                resource_fit_score=0.81,
                learning_risk_level="medium",
                weak_knowledge_tags=["multi-step synthesis"],
                recommended_resource_types=["practice_set", "concept_explainer"],
                recommended_plan_adjustments=[
                    "add targeted algebra practice",
                ],
                diagnosis_status="ready",
                llm_diagnosis="Student benefits from guided retry after feedback.",
                adjustment_rationale="Recent practice shows partial mastery but weak transfer.",
                student_facing_summary="You are close; one more guided practice set should help.",
                updated_at="2026-05-23T09:04:00Z",
            ),
            created_at="2026-05-23T09:00:00Z",
            updated_at="2026-05-23T09:05:00Z",
        )

        repository.save(run)

        stored = repository.get_by_run_id("run_assessment")
        self.assertIsNotNone(stored)
        assert stored is not None
        self.assertEqual(stored["assessment_summary"]["knowledge_mastery"], 0.72)
        self.assertEqual(stored["assessment_summary"]["resource_fit_score"], 0.81)
        self.assertEqual(stored["assessment_summary"]["diagnosis_status"], "ready")
        self.assertEqual(
            stored["assessment_summary"]["llm_diagnosis"],
            "Student benefits from guided retry after feedback.",
        )

        round_tripped = repository.get_model_by_run_id("run_assessment")
        self.assertIsNotNone(round_tripped)
        assert round_tripped is not None
        self.assertIsInstance(round_tripped.assessment_summary, AssessmentSummary)
        self.assertEqual(round_tripped.assessment_summary.learning_risk_level, "medium")
        self.assertEqual(
            round_tripped.assessment_summary.student_facing_summary,
            "You are close; one more guided practice set should help.",
        )
        self.assertEqual(
            round_tripped.assessment_summary.recommended_plan_adjustments[0],
            "add targeted algebra practice",
        )

    def test_run_from_mapping_defaults_missing_assessment_summary_to_none(self) -> None:
        run = Run.from_mapping(
            {
                "run_id": "legacy_run",
                "status": "completed",
                "current_stage": "stage_3_output",
                "created_at": "2026-05-22T09:00:00Z",
                "updated_at": "2026-05-22T09:05:00Z",
            }
        )

        self.assertIsNone(run.assessment_summary)
        self.assertIsNone(run.to_dict()["assessment_summary"])

    def test_recompute_assessment_aggregates_recent_windows_and_updates_profiles(self) -> None:
        run_repository = InMemoryRunRepository()
        event_repository = LearningEventRepository()
        student_profile_repository = InMemoryStudentProfileRepository()

        learner_profile = create_learner_profile(
            major_background="Computer Science",
            learning_goal="final-exam",
            weak_topics=["tree"],
            resource_preference=["concept_explainer"],
            time_budget="7_days",
        )
        run_repository.save(
            Run(
                run_id="run_1",
                student_id="student_1",
                status="completed",
                current_stage="stage_3_output",
                learner_profile=learner_profile,
                created_at="2026-05-23T09:00:00Z",
                updated_at="2026-05-23T09:00:00Z",
            )
        )
        student_profile_repository.upsert(
            student_id="student_1",
            learner_profile=learner_profile,
            source="initial_run",
        )

        for index, is_correct in enumerate([True, False, False, True, False, False]):
            event_repository.append(
                LearningEvent(
                    event_id=f"practice_{index}",
                    run_id="run_1",
                    student_id="student_1",
                    event_type="practice_answer_submitted",
                    card_id=f"practice_card_{index}",
                    stage_id="stage_2_practice",
                    created_at=f"2026-05-23T09:0{index}:00Z",
                    payload={
                        "is_correct": is_correct,
                        "knowledge_tags": ["graph"] if not is_correct else ["tree"],
                    },
                )
            )

        for index, resource_type in enumerate(
            [
                "concept_explainer",
                "practice_set",
                "practice_set",
                "practice_set",
                "practice_set",
                "concept_explainer",
            ]
        ):
            event_repository.append(
                LearningEvent(
                    event_id=f"feedback_{index}",
                    run_id="run_1",
                    student_id="student_1",
                    event_type="resource_feedback_submitted",
                    card_id=f"feedback_card_{index}",
                    stage_id="stage_2_practice",
                    created_at=f"2026-05-23T10:0{index}:00Z",
                    payload={
                        "resource_type": resource_type,
                        "helpfulness_rating": 5 if resource_type == "practice_set" else 2,
                        "difficulty_rating": 2,
                        "want_more_like_this": resource_type == "practice_set",
                    },
                )
            )

        service = RecomputeAssessmentService(
            run_repository=run_repository,
            learning_event_repository=event_repository,
            student_profile_repository=student_profile_repository,
        )

        updated_run = service.recompute("run_1")

        self.assertIsNotNone(updated_run.assessment_summary)
        assert updated_run.assessment_summary is not None
        self.assertEqual(updated_run.assessment_summary.knowledge_mastery, 0.2)
        self.assertEqual(updated_run.assessment_summary.resource_fit_score, 0.8)
        self.assertEqual(updated_run.assessment_summary.learning_risk_level, "high")
        self.assertEqual(updated_run.assessment_summary.weak_knowledge_tags, ["graph"])
        self.assertEqual(
            updated_run.assessment_summary.recommended_resource_types,
            ["practice_set"],
        )
        self.assertEqual(updated_run.assessment_summary.diagnosis_status, "pending")
        self.assertIsNone(updated_run.assessment_summary.llm_diagnosis)

        self.assertEqual(updated_run.learner_profile["weak_topics"]["value"], ["graph"])
        self.assertEqual(
            updated_run.learner_profile["resource_preference"]["value"],
            ["practice_set"],
        )

        stored_profile = student_profile_repository.get("student_1")
        self.assertIsNotNone(stored_profile)
        assert stored_profile is not None
        self.assertEqual(len(stored_profile["profile_history"]), 2)
        self.assertEqual(
            stored_profile["latest_profile"]["resource_preference"]["value"],
            ["practice_set"],
        )

    def test_recompute_skips_student_profile_sync_without_material_drift(self) -> None:
        run_repository = InMemoryRunRepository()
        event_repository = LearningEventRepository()
        student_profile_repository = InMemoryStudentProfileRepository()

        learner_profile = create_learner_profile(
            major_background="Computer Science",
            learning_goal="final-exam",
            weak_topics=["tree"],
            resource_preference=["concept_explainer"],
            time_budget="7_days",
        )
        run_repository.save(
            Run(
                run_id="run_2",
                student_id="student_2",
                status="completed",
                current_stage="stage_3_output",
                learner_profile=learner_profile,
                created_at="2026-05-23T09:00:00Z",
                updated_at="2026-05-23T09:00:00Z",
            )
        )
        student_profile_repository.upsert(
            student_id="student_2",
            learner_profile=learner_profile,
            source="initial_run",
        )

        for index in range(5):
            event_repository.append(
                LearningEvent(
                    event_id=f"practice_same_{index}",
                    run_id="run_2",
                    student_id="student_2",
                    event_type="practice_answer_submitted",
                    card_id=f"practice_card_same_{index}",
                    stage_id="stage_2_practice",
                    created_at=f"2026-05-23T09:1{index}:00Z",
                    payload={
                        "is_correct": index != 4,
                        "knowledge_tags": ["tree"],
                    },
                )
            )
            event_repository.append(
                LearningEvent(
                    event_id=f"feedback_same_{index}",
                    run_id="run_2",
                    student_id="student_2",
                    event_type="resource_feedback_submitted",
                    card_id=f"feedback_card_same_{index}",
                    stage_id="stage_2_practice",
                    created_at=f"2026-05-23T10:1{index}:00Z",
                    payload={
                        "resource_type": "concept_explainer",
                        "helpfulness_rating": 4,
                        "difficulty_rating": 2,
                        "want_more_like_this": True,
                    },
                )
            )

        service = RecomputeAssessmentService(
            run_repository=run_repository,
            learning_event_repository=event_repository,
            student_profile_repository=student_profile_repository,
        )

        updated_run = service.recompute("run_2")

        self.assertEqual(updated_run.learner_profile["weak_topics"]["value"], ["tree"])
        self.assertEqual(
            updated_run.learner_profile["resource_preference"]["value"],
            ["concept_explainer"],
        )

        stored_profile = student_profile_repository.get("student_2")
        self.assertIsNotNone(stored_profile)
        assert stored_profile is not None
        self.assertEqual(len(stored_profile["profile_history"]), 1)

    def test_diagnosis_client_returns_ready_fields(self) -> None:
        client = AssessmentDiagnosisClient()
        refreshed = client.refresh(
            AssessmentSummary(
                knowledge_mastery=0.6,
                resource_fit_score=0.7,
                learning_risk_level="medium",
                diagnosis_status="pending",
                updated_at="2026-05-23T11:00:00Z",
            )
        )

        self.assertEqual(refreshed["diagnosis_status"], "ready")
        self.assertIsInstance(refreshed["llm_diagnosis"], str)
        self.assertIsInstance(refreshed["adjustment_rationale"], str)
        self.assertIsInstance(refreshed["student_facing_summary"], str)

    def test_record_practice_attempt_returns_rule_scores_when_diagnosis_fails(self) -> None:
        run_repository = InMemoryRunRepository()
        event_repository = LearningEventRepository()
        learner_profile = create_learner_profile(
            major_background="Computer Science",
            learning_goal="final-exam",
            weak_topics=["tree"],
            resource_preference=["concept_explainer"],
            time_budget="7_days",
        )
        run_repository.save(
            Run(
                run_id="run_record_practice",
                student_id="student_3",
                status="completed",
                current_stage="stage_3_output",
                learner_profile=learner_profile,
                created_at="2026-05-23T09:00:00Z",
                updated_at="2026-05-23T09:00:00Z",
            )
        )

        recompute_service = RecomputeAssessmentService(
            run_repository=run_repository,
            learning_event_repository=event_repository,
        )

        class FailingDiagnosisClient:
            def refresh(self, assessment_summary):
                raise RuntimeError("diagnosis failed")

        service = RecordPracticeAttemptService(
            run_repository=run_repository,
            learning_event_repository=event_repository,
            recompute_assessment_service=recompute_service,
            diagnosis_client=FailingDiagnosisClient(),
        )

        result = service.execute(
            run_id="run_record_practice",
            card_id="card_practice_1",
            stage_id="stage_2_practice",
            question_id="q_bfs_001",
            knowledge_tags=["graph"],
            is_correct=False,
            attempt_count=2,
            response_text="DFS",
            confidence_level="medium",
        )

        self.assertEqual(result["diagnosis_status"], "failed")
        self.assertEqual(result["knowledge_mastery"], 0.0)
        self.assertEqual(len(event_repository.list_by_run("run_record_practice")), 1)

    def test_record_resource_feedback_appends_event_and_recomputes(self) -> None:
        run_repository = InMemoryRunRepository()
        event_repository = LearningEventRepository()
        learner_profile = create_learner_profile(
            major_background="Computer Science",
            learning_goal="final-exam",
            weak_topics=["tree"],
            resource_preference=["concept_explainer"],
            time_budget="7_days",
        )
        run_repository.save(
            Run(
                run_id="run_record_feedback",
                student_id="student_4",
                status="completed",
                current_stage="stage_3_output",
                learner_profile=learner_profile,
                created_at="2026-05-23T09:00:00Z",
                updated_at="2026-05-23T09:00:00Z",
            )
        )

        recompute_service = RecomputeAssessmentService(
            run_repository=run_repository,
            learning_event_repository=event_repository,
        )
        service = RecordResourceFeedbackService(
            run_repository=run_repository,
            learning_event_repository=event_repository,
            recompute_assessment_service=recompute_service,
            diagnosis_client=AssessmentDiagnosisClient(),
        )

        result = service.execute(
            run_id="run_record_feedback",
            card_id="card_feedback_1",
            stage_id="stage_2_practice",
            resource_type="practice_set",
            helpfulness_rating=5,
            difficulty_rating="appropriate",
            want_more_like_this=True,
            comment="Useful.",
        )

        self.assertEqual(result["diagnosis_status"], "ready")
        self.assertEqual(len(event_repository.list_by_run("run_record_feedback")), 1)


if __name__ == "__main__":
    unittest.main()
