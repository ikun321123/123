from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class LearningEvent:
    event_id: str
    run_id: str
    created_at: str
    student_id: str | None = None
    event_type: str = ""
    card_id: str | None = None
    stage_id: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)

    @property
    def event_kind(self) -> str:
        return self.event_type

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "LearningEvent":
        return cls(
            event_id=data["event_id"],
            run_id=data["run_id"],
            created_at=data["created_at"],
            student_id=data.get("student_id"),
            event_type=data.get("event_type", data.get("event_kind", "")),
            card_id=data.get("card_id"),
            stage_id=data.get("stage_id"),
            payload=deepcopy(data.get("payload", {})),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "run_id": self.run_id,
            "student_id": self.student_id,
            "event_type": self.event_type,
            "card_id": self.card_id,
            "stage_id": self.stage_id,
            "created_at": self.created_at,
            "payload": deepcopy(self.payload),
        }
