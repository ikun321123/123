from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class RetrievalSnapshot:
    snapshot_id: str
    knowledge_version: str
    unit_count: int
    unit_ids: list[str] = field(default_factory=list)
    matched_units: list[dict[str, Any]] = field(default_factory=list)
    affinity_buckets: dict[str, list[dict[str, Any]]] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "RetrievalSnapshot":
        return cls(
            snapshot_id=data["snapshot_id"],
            knowledge_version=data["knowledge_version"],
            unit_count=data["unit_count"],
            unit_ids=list(data.get("unit_ids", [])),
            matched_units=deepcopy(data.get("matched_units", [])),
            affinity_buckets=deepcopy(data.get("affinity_buckets", {})),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "knowledge_version": self.knowledge_version,
            "unit_count": self.unit_count,
            "unit_ids": list(self.unit_ids),
            "matched_units": deepcopy(self.matched_units),
            "affinity_buckets": deepcopy(self.affinity_buckets),
        }
