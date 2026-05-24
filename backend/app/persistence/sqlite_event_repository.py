from __future__ import annotations

from contextlib import closing
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable, Mapping

from app.domain.models.run_event import RunEvent
from app.persistence.sqlite_utils import connect, ensure_schema, json_dumps, json_loads


class SqliteRunEventRepository:
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        ensure_schema(self._db_path)

    def append(self, event: RunEvent | Mapping[str, Any]) -> RunEvent:
        model = self._coerce_event(event)
        with closing(connect(self._db_path)) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT OR REPLACE INTO run_events (
                        event_id,
                        run_id,
                        event_type,
                        stage,
                        payload_json,
                        created_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        model.event_id,
                        model.run_id,
                        model.event_type,
                        model.stage,
                        json_dumps(model.payload),
                        model.created_at,
                    ),
                )
        return RunEvent.from_mapping(model.to_dict())

    def list_by_run_id(
        self,
        run_id: str,
        *,
        after_event_id: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        models = self.list_models_by_run_id(run_id, after_event_id=after_event_id, limit=limit)
        return [event.to_dict() for event in models]

    def list_models_by_run_id(
        self,
        run_id: str,
        *,
        after_event_id: str | None = None,
        limit: int | None = None,
    ) -> list[RunEvent]:
        with closing(connect(self._db_path)) as connection:
            rows = connection.execute(
                """
                SELECT event_id, run_id, event_type, stage, payload_json, created_at
                FROM run_events
                WHERE run_id = ?
                ORDER BY created_at, event_id
                """,
                (run_id,),
            ).fetchall()

        events = [self._row_to_event(row) for row in rows]
        start_index = 0
        if after_event_id:
            for index, event in enumerate(events):
                if event.event_id == after_event_id:
                    start_index = index + 1
                    break
        selected = events[start_index:]
        if limit is not None:
            selected = selected[:limit]
        return [RunEvent.from_mapping(event.to_dict()) for event in selected]

    @staticmethod
    def _coerce_event(event: RunEvent | Mapping[str, Any]) -> RunEvent:
        if isinstance(event, RunEvent):
            return RunEvent.from_mapping(event.to_dict())
        return RunEvent.from_mapping(deepcopy(dict(event)))

    @staticmethod
    def _row_to_event(row: Any) -> RunEvent:
        return RunEvent.from_mapping(
            {
                "event_id": row["event_id"],
                "run_id": row["run_id"],
                "event_type": row["event_type"],
                "stage": row["stage"],
                "payload": json_loads(row["payload_json"], default={}),
                "created_at": row["created_at"],
            }
        )
