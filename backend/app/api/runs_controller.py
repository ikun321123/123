from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

from app.integrations.llm_generation_client import LlmConfigurationError

from .contracts import (
    AssessmentReader,
    PracticeAttemptHandler,
    ResourceFeedbackHandler,
    RunCancellationHandler,
    RunCardRegenerationHandler,
    RunCreationHandler,
    RunEventsReader,
    RunFollowupHandler,
    RunListReader,
    RunSnapshotReader,
    RunTasksReader,
)
from .dependencies import (
    get_assessment_reader,
    get_practice_attempt_handler,
    get_resource_feedback_handler,
    get_run_creation_handler,
    get_run_cancellation_handler,
    get_run_card_regeneration_handler,
    get_run_events_reader,
    get_run_followup_handler,
    get_run_list_reader,
    get_run_snapshot_reader,
    get_run_tasks_reader,
)
from .schemas import (
    AssessmentResponse,
    CancelRunResponse,
    CreateRunRequest,
    CreateRunResponse,
    FollowupRunRequest,
    FollowupRunResponse,
    PracticeAttemptRequest,
    RegenerateCardRequest,
    RegenerateCardResponse,
    ResourceFeedbackRequest,
    RunListResponse,
    RunEventsListResponse,
    RunSnapshotResponse,
    RunTasksListResponse,
)

router = APIRouter(prefix="/api/runs", tags=["runs"])


@router.get("", response_model=RunListResponse)
async def list_runs(
    reader: RunListReader = Depends(get_run_list_reader),
) -> RunListResponse:
    runs = await reader.list_runs()
    runs = sorted(
        runs,
        key=lambda run: str(run.get("updated_at") or run.get("created_at") or ""),
        reverse=True,
    )
    return RunListResponse.model_validate({"runs": runs})


@router.post("", response_model=CreateRunResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    payload: CreateRunRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    handler: RunCreationHandler = Depends(get_run_creation_handler),
) -> CreateRunResponse:
    try:
        result = await handler.create_run(
            payload.model_dump(),
            idempotency_key=idempotency_key,
        )
    except LlmConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"LLM configuration error: {exc}",
        ) from exc
    return CreateRunResponse.model_validate(result)


@router.get("/{run_id}", response_model=RunSnapshotResponse)
async def get_run_snapshot(
    run_id: str,
    reader: RunSnapshotReader = Depends(get_run_snapshot_reader),
) -> RunSnapshotResponse:
    snapshot = await reader.get_run_snapshot(run_id)
    if snapshot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run '{run_id}' was not found.",
        )

    return RunSnapshotResponse.model_validate(snapshot)


@router.get("/{run_id}/assessment", response_model=AssessmentResponse)
async def get_run_assessment(
    run_id: str,
    reader: AssessmentReader = Depends(get_assessment_reader),
) -> AssessmentResponse:
    assessment = await reader.get_run_assessment(run_id)
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Assessment for run '{run_id}' was not found.",
        )
    return AssessmentResponse.model_validate(assessment)


@router.get("/{run_id}/events", response_model=RunEventsListResponse)
async def list_run_events(
    run_id: str,
    limit: int = Query(default=50, ge=1, le=500),
    after_event_id: str | None = Query(default=None),
    reader: RunEventsReader = Depends(get_run_events_reader),
) -> RunEventsListResponse:
    events = await reader.list_run_events(
        run_id,
        limit=limit,
        after_event_id=after_event_id,
    )
    return RunEventsListResponse.model_validate({"run_id": run_id, "events": events})


@router.get("/{run_id}/tasks", response_model=RunTasksListResponse)
async def list_run_tasks(
    run_id: str,
    reader: RunTasksReader = Depends(get_run_tasks_reader),
) -> RunTasksListResponse:
    tasks = await reader.get_run_tasks(run_id)
    if tasks is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run '{run_id}' was not found.",
        )
    return RunTasksListResponse.model_validate({"run_id": run_id, "tasks": tasks})


@router.post("/{run_id}/practice-attempts", response_model=AssessmentResponse)
async def submit_practice_attempt(
    run_id: str,
    payload: PracticeAttemptRequest,
    handler: PracticeAttemptHandler = Depends(get_practice_attempt_handler),
) -> AssessmentResponse:
    result = await handler.record_practice_attempt(run_id, payload.model_dump())
    return AssessmentResponse.model_validate(result)


@router.post("/{run_id}/resource-feedback", response_model=AssessmentResponse)
async def submit_resource_feedback(
    run_id: str,
    payload: ResourceFeedbackRequest,
    handler: ResourceFeedbackHandler = Depends(get_resource_feedback_handler),
) -> AssessmentResponse:
    result = await handler.record_resource_feedback(run_id, payload.model_dump())
    return AssessmentResponse.model_validate(result)


@router.post("/{run_id}/cancel", response_model=CancelRunResponse)
async def cancel_run(
    run_id: str,
    handler: RunCancellationHandler = Depends(get_run_cancellation_handler),
) -> CancelRunResponse:
    result = await handler.cancel_run(run_id)
    return CancelRunResponse.model_validate(result)


@router.post("/{run_id}/actions/regenerate-card", response_model=RegenerateCardResponse)
async def regenerate_card(
    run_id: str,
    payload: RegenerateCardRequest,
    handler: RunCardRegenerationHandler = Depends(get_run_card_regeneration_handler),
) -> RegenerateCardResponse:
    result = await handler.regenerate_card(
        run_id,
        card_id=payload.card_id,
        stage_id=payload.stage_id,
    )
    return RegenerateCardResponse.model_validate(result)


@router.post("/{run_id}/followups", response_model=FollowupRunResponse)
async def submit_followup(
    run_id: str,
    payload: FollowupRunRequest,
    handler: RunFollowupHandler = Depends(get_run_followup_handler),
) -> FollowupRunResponse:
    result = await handler.submit_followup(
        run_id,
        message=payload.message,
        mode=payload.mode,
    )
    return FollowupRunResponse.model_validate(result)
