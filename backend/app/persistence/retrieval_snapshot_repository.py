from __future__ import annotations

from copy import deepcopy
from typing import Any, Iterable, Mapping

from app.domain.models import RetrievalSnapshot


class InMemoryRetrievalSnapshotRepository:
    def __init__(
        self,
        seed_snapshots: Iterable[RetrievalSnapshot | Mapping[str, Any]] | None = None,
    ) -> None:
        self._snapshots: dict[str, RetrievalSnapshot] = {}
        for snapshot in seed_snapshots or []:
            self.save(snapshot)

    def save(self, snapshot: RetrievalSnapshot | Mapping[str, Any]) -> RetrievalSnapshot:
        model = self._coerce_snapshot(snapshot)
        self._snapshots[model.snapshot_id] = model
        return RetrievalSnapshot.from_mapping(model.to_dict())

    def get(self, snapshot_id: str) -> RetrievalSnapshot | None:
        snapshot = self._snapshots.get(snapshot_id)
        return None if snapshot is None else RetrievalSnapshot.from_mapping(snapshot.to_dict())

    @staticmethod
    def _coerce_snapshot(snapshot: RetrievalSnapshot | Mapping[str, Any]) -> RetrievalSnapshot:
        if isinstance(snapshot, RetrievalSnapshot):
            return RetrievalSnapshot.from_mapping(snapshot.to_dict())
        return RetrievalSnapshot.from_mapping(deepcopy(dict(snapshot)))
