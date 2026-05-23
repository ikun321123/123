from __future__ import annotations

from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone

from app.domain.models.assessment import AssessmentSummary
from app.domain.models.run import Run
from app.persistence.learning_event_repository import LearningEventRepository
from app.persistence.student_profile_repository import InMemoryStudentProfileRepository


UTC = timezone.utc


class RecomputeAssessmentService:
    def __init__(
        self,
        *,
        run_repository,
        learning_event_repository: LearningEventRepository,
        student_profile_repository: InMemoryStudentProfileRepository | None = None,
    ) -> None:
        self._run_repository = run_repository
        self._learning_event_repository = learning_event_repository
        self._student_profile_repository = student_profile_repository

    def recompute(self, run_id: str) -> Run:
        run = self._run_repository.get_model_by_run_id(run_id)
        if run is None:
            raise ValueError(f"Unknown run_id: {run_id}")

        practice_events = self._learning_event_repository.list_recent_practice(run_id, limit=5)
        feedback_events = self._learning_event_repository.list_recent_feedback(run_id, limit=5)
        updated_at = datetime.now(UTC).isoformat()

        weak_tags = self._derive_weak_tags(practice_events)
        recommended_resource_types = self._derive_recommended_resource_types(
            feedback_events,
            current_preferences=self._profile_list_value(run.learner_profile, "resource_preference"),
        )

        run.assessment_summary = AssessmentSummary(
            knowledge_mastery=self._compute_knowledge_mastery(practice_events),
            resource_fit_score=self._compute_resource_fit_score(feedback_events),
            learning_risk_level=self._compute_learning_risk_level(practice_events),
            weak_knowledge_tags=weak_tags,
            recommended_resource_types=recommended_resource_types,
            recommended_plan_adjustments=self._build_plan_adjustments(
                weak_tags=weak_tags,
                recommended_resource_types=recommended_resource_types,
            ),
            diagnosis_status="pending",
            llm_diagnosis=None,
            adjustment_rationale=None,
            student_facing_summary=None,
            updated_at=updated_at,
        )

        original_profile = deepcopy(run.learner_profile)
        run.learner_profile = self._updated_learner_profile(
            learner_profile=run.learner_profile,
            weak_tags=weak_tags,
            recommended_resource_types=recommended_resource_types,
            updated_at=updated_at,
        )
        run.updated_at = updated_at
        saved_run = self._run_repository.save(run)

        if self._should_sync_student_profile(
            before=original_profile,
            after=saved_run.learner_profile,
        ) and saved_run.student_id and self._student_profile_repository is not None:
            self._student_profile_repository.upsert(
                student_id=saved_run.student_id,
                learner_profile=saved_run.learner_profile,
                source="assessment_recomputed",
            )

        return saved_run

    def _compute_knowledge_mastery(self, practice_events) -> float:
        if not practice_events:
            return 0.0
        correct = sum(1 for event in practice_events if bool(event.payload.get("is_correct")))
        return round(correct / len(practice_events), 2)

    def _compute_resource_fit_score(self, feedback_events) -> float:
        if not feedback_events:
            return 0.0
        positive = sum(1 for event in feedback_events if bool(event.payload.get("want_more_like_this")))
        return round(positive / len(feedback_events), 2)

    def _compute_learning_risk_level(self, practice_events) -> str:
        mastery = self._compute_knowledge_mastery(practice_events)
        if mastery < 0.4:
            return "high"
        if mastery < 0.75:
            return "medium"
        return "low"

    def _derive_weak_tags(self, practice_events) -> list[str]:
        counter: Counter[str] = Counter()
        for event in practice_events:
            if bool(event.payload.get("is_correct")):
                continue
            for tag in event.payload.get("knowledge_tags", []):
                if isinstance(tag, str) and tag:
                    counter[tag] += 1
        if not counter:
            return []
        max_count = max(counter.values())
        return sorted(tag for tag, count in counter.items() if count == max_count)

    def _derive_recommended_resource_types(
        self,
        feedback_events,
        *,
        current_preferences: list[str],
    ) -> list[str]:
        preferred: Counter[str] = Counter()
        for event in feedback_events:
            resource_type = event.payload.get("resource_type")
            if not isinstance(resource_type, str) or not resource_type:
                continue
            if bool(event.payload.get("want_more_like_this")):
                preferred[resource_type] += 1

        if preferred:
            max_count = max(preferred.values())
            return sorted(kind for kind, count in preferred.items() if count == max_count)
        return list(current_preferences)

    def _build_plan_adjustments(
        self,
        *,
        weak_tags: list[str],
        recommended_resource_types: list[str],
    ) -> list[str]:
        adjustments: list[str] = []
        if weak_tags:
            adjustments.append(f"target extra practice on {', '.join(weak_tags)}")
        if recommended_resource_types:
            adjustments.append(
                f"prioritize resources of type {', '.join(recommended_resource_types)}"
            )
        return adjustments

    def _updated_learner_profile(
        self,
        *,
        learner_profile: dict[str, object],
        weak_tags: list[str],
        recommended_resource_types: list[str],
        updated_at: str,
    ) -> dict[str, object]:
        updated = deepcopy(learner_profile)
        changed = False

        if weak_tags and self._profile_list_value(updated, "weak_topics") != weak_tags:
            weak_topics = deepcopy(updated.get("weak_topics", {}))
            weak_topics["value"] = list(weak_tags)
            weak_topics["evidence"] = "Recent practice errors concentrated on these topics."
            weak_topics["updated_at"] = updated_at
            updated["weak_topics"] = weak_topics
            changed = True

        if (
            recommended_resource_types
            and self._profile_list_value(updated, "resource_preference") != recommended_resource_types
        ):
            resource_preference = deepcopy(updated.get("resource_preference", {}))
            resource_preference["value"] = list(recommended_resource_types)
            resource_preference["evidence"] = "Recent feedback favored these resource types."
            resource_preference["updated_at"] = updated_at
            updated["resource_preference"] = resource_preference
            changed = True

        if changed:
            updated["last_updated_at"] = updated_at
        return updated

    def _should_sync_student_profile(
        self,
        *,
        before: dict[str, object],
        after: dict[str, object],
    ) -> bool:
        return (
            self._profile_list_value(before, "weak_topics")
            != self._profile_list_value(after, "weak_topics")
            or self._profile_list_value(before, "resource_preference")
            != self._profile_list_value(after, "resource_preference")
        )

    def _profile_list_value(self, learner_profile: dict[str, object], key: str) -> list[str]:
        raw_value = learner_profile.get(key, [])
        if isinstance(raw_value, dict):
            value = raw_value.get("value", [])
        else:
            value = raw_value
        if not isinstance(value, list):
            return []
        return [item for item in value if isinstance(item, str)]
