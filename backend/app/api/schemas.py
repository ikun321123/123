from __future__ import annotations

from datetime import datetime
from typing import Any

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


class FollowupRunRequest(BaseModel):
    message: str = Field(min_length=1)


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
