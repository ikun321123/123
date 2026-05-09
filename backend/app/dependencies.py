from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from datetime import datetime, timezone
from typing import Any

from app.application.create_run_service import CreateRunService
from app.application.get_run_snapshot_service import GetRunSnapshotService
from app.orchestration.demo_orchestrator import DemoRunOrchestrator
from app.persistence.in_memory import InMemoryEventRepository, InMemoryRunRepository
from app.streaming.sse_publisher import SsePublisher


UTC = timezone.utc


class RunCreationHandlerAdapter:
    def __init__(self, create_run_service: CreateRunService, orchestrator: DemoRunOrchestrator) -> None:
        self._service = create_run_service
        self._orchestrator = orchestrator

    async def create_run(
        self,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        from app.application.create_run_service import CreateRunCommand

        result = self._service.execute(
            CreateRunCommand(
                user_input=payload["user_input"],
                goal_type=payload.get("goal_type"),
                time_budget=payload.get("time_budget"),
                preferred_resource_style=payload.get("preferred_resource_style"),
                course_scope=payload.get("course_scope"),
                idempotency_key=idempotency_key,
            )
        )
        asyncio.create_task(self._orchestrator.advance_run(result.run_id))
        return {
            "run_id": result.run_id,
            "status": result.status,
            "current_stage": result.current_stage,
            "stream_url": result.stream_url,
            "poll_url": result.poll_url,
            "created_at": result.created_at,
        }


class RunSnapshotReaderAdapter:
    def __init__(self, get_run_snapshot_service: GetRunSnapshotService) -> None:
        self._service = get_run_snapshot_service

    async def get_run_snapshot(self, run_id: str) -> dict[str, Any] | None:
        return self._service.execute(run_id)


class RunEventsReaderAdapter:
    def __init__(self, event_repository: InMemoryEventRepository) -> None:
        self._event_repository = event_repository

    async def list_run_events(
        self,
        run_id: str,
        *,
        limit: int = 50,
        after_event_id: str | None = None,
    ) -> list[dict[str, Any]]:
        return self._event_repository.list_by_run_id(
            run_id,
            after_event_id=after_event_id,
            limit=limit,
        )


class RunCancellationHandlerAdapter:
    def __init__(self, run_repository: InMemoryRunRepository, event_repository: InMemoryEventRepository) -> None:
        self._run_repository = run_repository
        self._event_repository = event_repository

    async def cancel_run(self, run_id: str) -> dict[str, Any]:
        run = self._run_repository.get_model_by_run_id(run_id)
        if run is None:
            return {
                "run_id": run_id,
                "status": "not_found",
                "current_stage": None,
                "message": "run not found",
            }

        run.status = "cancelled"
        run.cancel_state = "cancelled"
        run.updated_at = datetime.now(UTC).isoformat()
        self._run_repository.save(run)
        self._event_repository.append(
            {
                "event_id": f"evt_cancel_{run_id}",
                "run_id": run_id,
                "event_type": "run_cancelled",
                "stage": "system",
                "payload": {"message": "本次生成已取消"},
                "created_at": run.updated_at,
            }
        )
        return {
            "run_id": run.run_id,
            "status": run.status,
            "current_stage": run.current_stage,
            "message": "本次生成已取消",
        }


class RunEventStreamAdapter:
    def __init__(self, event_repository: InMemoryEventRepository) -> None:
        self._event_repository = event_repository

    async def stream_events(
        self,
        run_id: str,
        *,
        last_event_id: str | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        cursor = last_event_id
        heartbeat_counter = 0
        for _ in range(80):
            events = self._event_repository.list_by_run_id(
                run_id,
                after_event_id=cursor,
                limit=200,
            )
            if events:
                for event in events:
                    cursor = event["event_id"]
                    yield {
                        "id": event["event_id"],
                        "event": event["event_type"],
                        "data": event,
                    }
                if events[-1]["event_type"] in {"run_completed", "run_failed", "run_cancelled"}:
                    yield {
                        "event": "heartbeat",
                        "data": {"run_id": run_id, "ok": True},
                    }
                    return

            heartbeat_counter += 1
            if heartbeat_counter % 4 == 0:
                yield {
                    "event": "heartbeat",
                    "data": {"run_id": run_id, "ok": True},
                }
            await asyncio.sleep(0.25)


class DependencyContainer:
    def __init__(self) -> None:
        self.run_repository = InMemoryRunRepository()
        self.event_repository = InMemoryEventRepository()
        self.sse_publisher = SsePublisher()
        self.orchestrator = DemoRunOrchestrator(self.run_repository, self.event_repository)

    def create_run_service(self) -> CreateRunService:
        return CreateRunService(self.run_repository, self.event_repository)

    def get_run_snapshot_service(self) -> GetRunSnapshotService:
        return GetRunSnapshotService(self.run_repository)

    def create_run_creation_handler(self) -> RunCreationHandlerAdapter:
        return RunCreationHandlerAdapter(self.create_run_service(), self.orchestrator)

    def create_run_snapshot_reader(self) -> RunSnapshotReaderAdapter:
        return RunSnapshotReaderAdapter(self.get_run_snapshot_service())

    def create_run_events_reader(self) -> RunEventsReaderAdapter:
        return RunEventsReaderAdapter(self.event_repository)

    def create_run_cancellation_handler(self) -> RunCancellationHandlerAdapter:
        return RunCancellationHandlerAdapter(self.run_repository, self.event_repository)

    def create_run_event_stream(self) -> RunEventStreamAdapter:
        return RunEventStreamAdapter(self.event_repository)


container = DependencyContainer()
