from __future__ import annotations

from fastapi import APIRouter, Depends, Header
from fastapi.responses import StreamingResponse

from .contracts import RunEventStream
from .dependencies import get_run_event_stream
from ..streaming import EventSerializer, SsePublisher

router = APIRouter(prefix="/api/runs", tags=["stream"])


@router.get("/{run_id}/stream")
async def stream_run_events(
    run_id: str,
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    event_stream: RunEventStream = Depends(get_run_event_stream),
) -> StreamingResponse:
    serializer = EventSerializer()
    publisher = SsePublisher(serializer=serializer)

    async def event_source():
        async for raw_event in event_stream.stream_events(
            run_id,
            last_event_id=last_event_id,
        ):
            yield publisher.publish(raw_event)

    return StreamingResponse(
        event_source(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
