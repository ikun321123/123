from __future__ import annotations

from contextlib import closing
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable, Mapping

from app.domain.models.learning_event import LearningEvent
from app.persistence.sqlite_utils import connect, ensure_schema, json_dumps, json_loads


class SqliteLearningEventRepository:
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        ensure_schema(self._db_path)

    def append(self, event: LearningEvent | Mapping[str, object]) -> LearningEvent:
        model = self._coerce_event(event)
        with closing(connect(self._db_path)) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT OR REPLACE INTO learning_events (
                        event_id,
                        run_id,
                        student_id,
                        event_type,
                        card_id,
                        stage_id,
                        created_at,
                        payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        model.event_id,
                        model.run_id,
                        model.student_id,
                        model.event_type,
                        model.card_id,
                        model.stage_id,
                        model.created_at,
                        json_dumps(model.payload),
                    ),
                )
        return LearningEvent.from_mapping(model.to_dict())

    def list_by_run(self, run_id: str) -> list[LearningEvent]:
        with closing(connect(self._db_path)) as connection:
            rows = connection.execute(
                """
                SELECT
                    event_id,
                    run_id,
                    student_id,
                    event_type,
                    card_id,
                    stage_id,
                    created_at,
                    payload_json
                FROM learning_events
                WHERE run_id = ?
                ORDER BY created_at, event_id
                """,
                (run_id,),
            ).fetchall()
        return [self._row_to_event(row) for row in rows]

    def list_recent_practice(self, run_id: str, limit: int = 5) -> list[LearningEvent]:
        return self._list_recent_by_type(run_id, event_type="practice_answer_submitted", limit=limit)

    def list_recent_feedback(self, run_id: str, limit: int = 5) -> list[LearningEvent]:
        return self._list_recent_by_type(run_id, event_type="resource_feedback_submitted", limit=limit)

    def _list_recent_by_type(
        self,
        run_id: str,
        *,
        event_type: str,
        limit: int,
    ) -> list[LearningEvent]:
        filtered = [event for event in self.list_by_run(run_id) if event.event_type == event_type]
        return [
            LearningEvent.from_mapping(event.to_dict())
            for event in filtered[-limit:]
        ]

    @staticmethod
    def _coerce_event(event: LearningEvent | Mapping[str, object]) -> LearningEvent:
        if isinstance(event, LearningEvent):
            return LearningEvent.from_mapping(event.to_dict())
        return LearningEvent.from_mapping(deepcopy(dict(event)))

    @staticmethod
    def _row_to_event(row: Any) -> LearningEvent:
        return LearningEvent.from_mapping(
            {
                "event_id": row["event_id"],
                "run_id": row["run_id"],
                "student_id": row["student_id"],
                "event_type": row["event_type"],
                "card_id": row["card_id"],
                "stage_id": row["stage_id"],
                "created_at": row["created_at"],
                "payload": json_loads(row["payload_json"], default={}),
            }
        )
