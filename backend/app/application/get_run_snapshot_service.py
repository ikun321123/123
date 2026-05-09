from __future__ import annotations

from typing import Any


class GetRunSnapshotService:
    def __init__(self, run_repository: Any) -> None:
        self._run_repository = run_repository

    def execute(self, run_id: str) -> dict[str, Any] | None:
        return self._run_repository.get_by_run_id(run_id)

