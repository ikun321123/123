from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class RunEvent:
    event_id: str
    run_id: str
    event_type: str
    stage: str
    payload: dict[str, Any] = field(default_factory=dict)
    created_at: str = ""

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "RunEvent":
        return cls(
            event_id=data["event_id"],
            run_id=data["run_id"],
            event_type=data["event_type"],
            stage=data.get("stage", "system"),
            payload=deepcopy(data.get("payload", {})),
            created_at=data.get("created_at", ""),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "run_id": self.run_id,
            "event_type": self.event_type,
            "stage": self.stage,
            "payload": deepcopy(self.payload),
            "created_at": self.created_at,
        }
