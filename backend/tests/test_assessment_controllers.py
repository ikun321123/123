from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import asyncio
from fastapi import HTTPException

from app.api.runs_controller import (
    get_run_assessment,
    submit_practice_attempt,
    submit_resource_feedback,
)
from app.api.schemas import (
    AssessmentResponse,
    PracticeAttemptRequest,
    ResourceFeedbackRequest,
)


class _StubAssessmentReader:
    async def get_run_assessment(self, run_id: str) -> dict[str, object] | None:
        if run_id == "missing":
            return None
        return {
            "knowledge_mastery": 0.5,
            "resource_fit_score": 0.8,
            "learning_risk_level": "medium",
            "weak_knowledge_tags": ["graph"],
            "recommended_resource_types": ["practice_set"],
            "recommended_plan_adjustments": ["add one more practice round"],
            "diagnosis_status": "pending",
            "llm_diagnosis": None,
            "adjustment_rationale": None,
            "student_facing_summary": None,
            "updated_at": "2026-05-23T10:00:00Z",
        }


class _StubPracticeAttemptHandler:
    async def record_practice_attempt(self, run_id: str, payload: dict[str, object]) -> dict[str, object]:
        self.payload = payload
        return {
            "knowledge_mastery": 0.25,
            "resource_fit_score": 0.6,
            "learning_risk_level": "high",
            "weak_knowledge_tags": list(payload.get("knowledge_tags", [])),
            "recommended_resource_types": ["concept_explainer"],
            "recommended_plan_adjustments": ["add targeted remediation"],
            "diagnosis_status": "failed",
            "llm_diagnosis": None,
            "adjustment_rationale": None,
            "student_facing_summary": None,
            "updated_at": "2026-05-23T10:05:00Z",
        }


class _StubResourceFeedbackHandler:
    async def record_resource_feedback(self, run_id: str, payload: dict[str, object]) -> dict[str, object]:
        return {
            "knowledge_mastery": 0.5,
            "resource_fit_score": 0.9,
            "learning_risk_level": "medium",
            "weak_knowledge_tags": ["graph"],
            "recommended_resource_types": [str(payload.get("resource_type"))],
            "recommended_plan_adjustments": ["keep this resource style"],
            "diagnosis_status": "ready",
            "llm_diagnosis": "Diagnosis ready.",
            "adjustment_rationale": "Keep practicing.",
            "student_facing_summary": "You are making progress.",
            "updated_at": "2026-05-23T10:06:00Z",
        }


class TestAssessmentControllers(unittest.TestCase):
    def test_get_run_assessment_returns_serialized_assessment(self) -> None:
        response = asyncio.run(
            get_run_assessment(
                "run_record_1",
                reader=_StubAssessmentReader(),
            )
        )

        self.assertIsInstance(response, AssessmentResponse)
        self.assertEqual(response.learning_risk_level, "medium")
        self.assertEqual(response.diagnosis_status, "pending")

    def test_get_run_assessment_returns_404_when_missing(self) -> None:
        with self.assertRaises(HTTPException) as context:
            asyncio.run(
                get_run_assessment(
                    "missing",
                    reader=_StubAssessmentReader(),
                )
            )

        self.assertEqual(context.exception.status_code, 404)

    def test_post_practice_attempt_returns_latest_assessment(self) -> None:
        handler = _StubPracticeAttemptHandler()
        response = asyncio.run(
            submit_practice_attempt(
                "run_record_1",
                payload=PracticeAttemptRequest(
                    card_id="card_practice_1",
                    stage_id="stage_2_practice",
                    question_id="q_bfs_001",
                    knowledge_tags=["graph"],
                    is_correct=False,
                    attempt_count=2,
                    response_text="DFS",
                    confidence_level="medium",
                ),
                handler=handler,
            )
        )

        self.assertEqual(response.learning_risk_level, "high")
        self.assertEqual(response.diagnosis_status, "failed")
        self.assertEqual(response.weak_knowledge_tags, ["graph"])
        self.assertEqual(handler.payload["is_correct"], False)

    def test_post_resource_feedback_returns_latest_assessment(self) -> None:
        response = asyncio.run(
            submit_resource_feedback(
                "run_record_1",
                payload=ResourceFeedbackRequest(
                    card_id="card_feedback_1",
                    stage_id="stage_2_practice",
                    resource_type="practice_set",
                    helpfulness_rating=5,
                    difficulty_rating="appropriate",
                    want_more_like_this=True,
                    comment="Useful set.",
                ),
                handler=_StubResourceFeedbackHandler(),
            )
        )

        self.assertEqual(response.resource_fit_score, 0.9)
        self.assertEqual(response.diagnosis_status, "ready")
        self.assertEqual(response.recommended_resource_types, ["practice_set"])


if __name__ == "__main__":
    unittest.main()
