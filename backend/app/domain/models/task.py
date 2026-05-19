from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Literal


TaskStatus = Literal[
    "queued",
    "running",
    "succeeded",
    "failed",
    "cancelled",
    "timed_out",
]

VALID_TASK_STATUSES = {
    "queued",
    "running",
    "succeeded",
    "failed",
    "cancelled",
    "timed_out",
}


@dataclass(slots=True)
class QueueTask:
    task_id: str
    run_id: str
    task_type: str
    stage_id: str
    target_card_type: str | None
    generation_revision: int
    snapshot_id: str | None
    status: TaskStatus = "queued"
    attempt: int = 0
    max_attempts: int = 1
    depends_on: list[str] = field(default_factory=list)
    payload: dict[str, Any] = field(default_factory=dict)
    result: dict[str, Any] | None = None
    error: dict[str, Any] | str | None = None
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self) -> None:
        self.status = self._validate_status(self.status)

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "QueueTask":
        return cls(
            task_id=data["task_id"],
            run_id=data["run_id"],
            task_type=data["task_type"],
            stage_id=data["stage_id"],
            target_card_type=data.get("target_card_type"),
            generation_revision=data["generation_revision"],
            snapshot_id=data.get("snapshot_id"),
            status=data.get("status", "queued"),
            attempt=data.get("attempt", 0),
            max_attempts=data.get("max_attempts", 1),
            depends_on=list(data.get("depends_on", [])),
            payload=deepcopy(data.get("payload", {})),
            result=deepcopy(data.get("result")),
            error=deepcopy(data.get("error")),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "run_id": self.run_id,
            "task_type": self.task_type,
            "stage_id": self.stage_id,
            "target_card_type": self.target_card_type,
            "generation_revision": self.generation_revision,
            "snapshot_id": self.snapshot_id,
            "status": self.status,
            "attempt": self.attempt,
            "max_attempts": self.max_attempts,
            "depends_on": list(self.depends_on),
            "payload": deepcopy(self.payload),
            "result": deepcopy(self.result),
            "error": deepcopy(self.error),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @staticmethod
    def _validate_status(status: str) -> TaskStatus:
        if status not in VALID_TASK_STATUSES:
            raise ValueError(f"Unknown task status: {status}")
        return status
