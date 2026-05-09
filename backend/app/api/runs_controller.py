from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

from .contracts import (
    RunCancellationHandler,
    RunCreationHandler,
    RunEventsReader,
    RunSnapshotReader,
)
from .dependencies import (
    get_run_creation_handler,
    get_run_cancellation_handler,
    get_run_events_reader,
    get_run_snapshot_reader,
)
from .schemas import (
    CancelRunResponse,
    CreateRunRequest,
    CreateRunResponse,
    RunEventsListResponse,
    RunSnapshotResponse,
)

router = APIRouter(prefix="/api/runs", tags=["runs"])


@router.post("", response_model=CreateRunResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    payload: CreateRunRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    handler: RunCreationHandler = Depends(get_run_creation_handler),
) -> CreateRunResponse:
    result = await handler.create_run(
        payload.model_dump(),
        idempotency_key=idempotency_key,
    )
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


@router.post("/{run_id}/cancel", response_model=CancelRunResponse)
async def cancel_run(
    run_id: str,
    handler: RunCancellationHandler = Depends(get_run_cancellation_handler),
) -> CancelRunResponse:
    result = await handler.cancel_run(run_id)
    return CancelRunResponse.model_validate(result)
