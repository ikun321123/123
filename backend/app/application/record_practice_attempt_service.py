from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.domain.models.learning_event import LearningEvent


UTC = timezone.utc


class RecordPracticeAttemptService:
    def __init__(
        self,
        *,
        run_repository,
        learning_event_repository,
        recompute_assessment_service,
        diagnosis_client=None,
    ) -> None:
        self._run_repository = run_repository
        self._learning_event_repository = learning_event_repository
        self._recompute_assessment_service = recompute_assessment_service
        self._diagnosis_client = diagnosis_client

    def execute(
        self,
        *,
        run_id: str,
        card_id: str,
        stage_id: str,
        question_id: str,
        knowledge_tags: list[str],
        is_correct: bool,
        attempt_count: int,
        response_text: str,
        confidence_level: str | None = None,
    ) -> dict[str, object]:
        run = self._run_repository.get_model_by_run_id(run_id)
        if run is None:
            raise ValueError(f"Unknown run_id: {run_id}")

        event = LearningEvent(
            event_id=f"evt_{uuid4().hex[:12]}",
            run_id=run_id,
            student_id=run.student_id,
            event_type="practice_answer_submitted",
            card_id=card_id,
            stage_id=stage_id,
            created_at=datetime.now(UTC).isoformat(),
            payload={
                "question_id": question_id,
                "knowledge_tags": list(knowledge_tags),
                "is_correct": is_correct,
                "attempt_count": attempt_count,
                "response_text": response_text,
                "confidence_level": confidence_level,
            },
        )
        self._learning_event_repository.append(event)
        updated_run = self._recompute_assessment_service.recompute(run_id)
        return self._refresh_or_fail(updated_run)

    def _refresh_or_fail(self, run) -> dict[str, object]:
        summary = run.assessment_summary
        if summary is None:
            return {"diagnosis_status": "failed"}
        if self._diagnosis_client is None:
            return summary.to_dict()
        try:
            refreshed = self._diagnosis_client.refresh(summary)
        except Exception:
            failed = summary.to_dict()
            failed["diagnosis_status"] = "failed"
            failed.setdefault("llm_diagnosis", None)
            failed.setdefault("adjustment_rationale", None)
            failed.setdefault("student_facing_summary", None)
            run.assessment_summary = type(summary).from_mapping(failed)
            self._run_repository.save(run)
            return failed
        run.assessment_summary = type(summary).from_mapping(refreshed)
        self._run_repository.save(run)
        return refreshed
