from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from app.domain.models import QueueTask, RetrievalSnapshot, Run
from app.domain.models.learning_event import LearningEvent
from app.domain.models.run_event import RunEvent


@runtime_checkable
class RunRepositoryProtocol(Protocol):
    def save(self, run: Run | dict[str, Any]) -> Run: ...
    def get_by_run_id(self, run_id: str) -> dict[str, Any] | None: ...
    def get_model_by_run_id(self, run_id: str) -> Run | None: ...
    def get_by_idempotency_key(self, idempotency_key: str) -> dict[str, Any] | None: ...
    def list_all(self) -> list[dict[str, Any]]: ...


@runtime_checkable
class RunEventRepositoryProtocol(Protocol):
    def append(self, event: RunEvent | dict[str, Any]) -> RunEvent: ...
    def list_by_run_id(
        self,
        run_id: str,
        *,
        after_event_id: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]: ...
    def list_models_by_run_id(
        self,
        run_id: str,
        *,
        after_event_id: str | None = None,
        limit: int | None = None,
    ) -> list[RunEvent]: ...


@runtime_checkable
class TaskRepositoryProtocol(Protocol):
    def save(self, task: QueueTask | dict[str, Any]) -> QueueTask: ...
    def get(self, task_id: str) -> QueueTask | None: ...
    def list_by_run(self, run_id: str) -> list[QueueTask]: ...
    def list_runnable_tasks(self, *, limit: int | None = None) -> list[QueueTask]: ...
    def find_duplicate(
        self,
        *,
        run_id: str,
        generation_revision: int,
        stage_id: str,
        task_type: str,
        target_card_type: str | None,
    ) -> QueueTask | None: ...


@runtime_checkable
class RetrievalSnapshotRepositoryProtocol(Protocol):
    def save(self, snapshot: RetrievalSnapshot | dict[str, Any]) -> RetrievalSnapshot: ...
    def get(self, snapshot_id: str) -> RetrievalSnapshot | None: ...


@runtime_checkable
class LearningEventRepositoryProtocol(Protocol):
    def append(self, event: LearningEvent | dict[str, object]) -> LearningEvent: ...
    def list_by_run(self, run_id: str) -> list[LearningEvent]: ...
    def list_recent_practice(self, run_id: str, limit: int = 5) -> list[LearningEvent]: ...
    def list_recent_feedback(self, run_id: str, limit: int = 5) -> list[LearningEvent]: ...
