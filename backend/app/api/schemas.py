from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ApiEnvelope(BaseModel):
    model_config = ConfigDict(extra="allow")


class FailureMetadata(ApiEnvelope):
    source: str | None = None
    task_id: str | None = None
    message: str | None = None


class CreateRunRequest(BaseModel):
    user_input: str
    goal_type: str | None = None
    time_budget: str | None = None
    preferred_resource_style: list[str] = Field(default_factory=list)
    course_scope: list[str] = Field(default_factory=list)
    student_id: str | None = None


FollowupMode = Literal["run_revision", "tutor_question"]


class FollowupRunRequest(BaseModel):
    message: str = Field(min_length=1)
    mode: FollowupMode = "run_revision"


class CreateRunResponse(ApiEnvelope):
    run_id: str
    status: str
    current_stage: str
    stream_url: str
    poll_url: str
    created_at: datetime


class RunSnapshotResponse(ApiEnvelope):
    run_id: str
    status: str
    current_stage: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    failure: FailureMetadata | None = None


class RunSummaryResponse(ApiEnvelope):
    run_id: str
    status: str
    current_stage: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    failure: FailureMetadata | None = None


class RunListResponse(BaseModel):
    runs: list[RunSummaryResponse]


class StudentProfileResponse(ApiEnvelope):
    student_id: str
    latest_profile: dict[str, Any]
    profile_history: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None


class AssessmentResponse(ApiEnvelope):
    knowledge_mastery: float | int | None = None
    resource_fit_score: float | None = None
    learning_risk_level: str | None = None
    weak_knowledge_tags: list[str] = Field(default_factory=list)
    recommended_resource_types: list[str] = Field(default_factory=list)
    recommended_plan_adjustments: list[str] = Field(default_factory=list)
    diagnosis_status: str | None = None
    llm_diagnosis: str | None = None
    adjustment_rationale: str | None = None
    student_facing_summary: str | None = None
    updated_at: datetime | None = None


class PracticeAttemptRequest(BaseModel):
    card_id: str
    stage_id: str
    question_id: str
    knowledge_tags: list[str] = Field(default_factory=list)
    is_correct: bool
    attempt_count: int = Field(ge=1)
    response_text: str
    confidence_level: str | None = None


class ResourceFeedbackRequest(BaseModel):
    card_id: str
    stage_id: str
    resource_type: str
    helpfulness_rating: int = Field(ge=1, le=5)
    difficulty_rating: str
    want_more_like_this: bool
    comment: str | None = None


class RegenerateCardRequest(BaseModel):
    card_id: str
    stage_id: str | None = None


class RegenerateCardResponse(ApiEnvelope):
    run_id: str
    card_id: str
    stage_id: str | None = None
    status: str
    message: str | None = None
    updated_at: datetime | None = None


class RunEventPayload(ApiEnvelope):
    message: str | None = None
    current_stage: str | None = None
    question: str | None = None
    triggered_cards: list[str] | None = None
    failure: FailureMetadata | None = None


class RunEventResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    event_id: str
    event_type: str
    stage: str | None = None
    payload: RunEventPayload = Field(default_factory=RunEventPayload)
    created_at: datetime | None = None


class RunEventsListResponse(BaseModel):
    run_id: str
    events: list[RunEventResponse]


class RunTaskResponse(ApiEnvelope):
    task_id: str
    run_id: str
    task_type: str
    stage_id: str
    target_card_type: str | None = None
    generation_revision: int
    snapshot_id: str | None = None
    status: str
    attempt: int = 0
    max_attempts: int = 1
    depends_on: list[str] = Field(default_factory=list)
    payload: dict[str, Any] = Field(default_factory=dict)
    result: dict[str, Any] | None = None
    error: dict[str, Any] | str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class RunTasksListResponse(BaseModel):
    run_id: str
    tasks: list[RunTaskResponse]


class CancelRunResponse(ApiEnvelope):
    run_id: str
    status: str
    current_stage: str | None = None
    message: str | None = None


class FollowupRunResponse(ApiEnvelope):
    run_id: str
    status: str
    current_stage: str | None = None
    accepted_at: datetime


class TutorAnswerPayload(ApiEnvelope):
    message: str
    question: str
    current_stage: str
    triggered_cards: list[str] = Field(default_factory=list)
