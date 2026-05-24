from __future__ import annotations

from contextlib import closing
from copy import deepcopy
from pathlib import Path
from typing import Any, Mapping

from app.domain.models.resource_card import ResourceCard
from app.domain.models.run import Run
from app.persistence.sqlite_utils import connect, ensure_schema, json_dumps, json_loads


class SqliteRunRepository:
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        ensure_schema(self._db_path)

    def save(self, run: Run | Mapping[str, Any]) -> Run:
        model = self._coerce_run(run)
        previous = self.get_model_by_run_id(model.run_id)
        if previous is not None and previous.status == "cancelled":
            return previous
        if previous is not None and previous.cancel_state == "cancelled":
            return previous

        with closing(connect(self._db_path)) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT INTO runs (
                        run_id,
                        student_id,
                        status,
                        current_stage,
                        cancel_state,
                        generation_revision,
                        idempotency_key,
                        created_at,
                        updated_at,
                        run_deadline_at,
                        learner_profile_json,
                        learning_path_json,
                        cards_by_stage_json,
                        stage_slots_json,
                        sidebar_summary_json,
                        tutor_state_json,
                        failure_json,
                        retrieval_snapshot_summary_json,
                        assessment_summary_json,
                        timeouts_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(run_id) DO UPDATE SET
                        student_id = excluded.student_id,
                        status = excluded.status,
                        current_stage = excluded.current_stage,
                        cancel_state = excluded.cancel_state,
                        generation_revision = excluded.generation_revision,
                        idempotency_key = excluded.idempotency_key,
                        created_at = excluded.created_at,
                        updated_at = excluded.updated_at,
                        run_deadline_at = excluded.run_deadline_at,
                        learner_profile_json = excluded.learner_profile_json,
                        learning_path_json = excluded.learning_path_json,
                        cards_by_stage_json = excluded.cards_by_stage_json,
                        stage_slots_json = excluded.stage_slots_json,
                        sidebar_summary_json = excluded.sidebar_summary_json,
                        tutor_state_json = excluded.tutor_state_json,
                        failure_json = excluded.failure_json,
                        retrieval_snapshot_summary_json = excluded.retrieval_snapshot_summary_json,
                        assessment_summary_json = excluded.assessment_summary_json,
                        timeouts_json = excluded.timeouts_json
                    """,
                    self._row_values(model),
                )
        return Run.from_mapping(model.to_dict())

    def get_by_run_id(self, run_id: str) -> dict[str, Any] | None:
        run = self.get_model_by_run_id(run_id)
        return None if run is None else run.to_dict()

    def get_model_by_run_id(self, run_id: str) -> Run | None:
        with closing(connect(self._db_path)) as connection:
            row = connection.execute(
                "SELECT * FROM runs WHERE run_id = ?",
                (run_id,),
            ).fetchone()
        return None if row is None else self._row_to_run(row)

    def get_by_idempotency_key(self, idempotency_key: str) -> dict[str, Any] | None:
        with closing(connect(self._db_path)) as connection:
            row = connection.execute(
                "SELECT * FROM runs WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
        if row is None:
            return None
        return self._row_to_run(row).to_dict()

    def list_all(self) -> list[dict[str, Any]]:
        with closing(connect(self._db_path)) as connection:
            rows = connection.execute(
                "SELECT * FROM runs ORDER BY updated_at DESC, run_id DESC"
            ).fetchall()
        return [self._row_to_run(row).to_dict() for row in rows]

    def set_cards_for_stage(
        self,
        run_id: str,
        stage_id: str,
        cards: list[dict[str, Any]] | list[Any],
        *,
        updated_at: str | None = None,
    ) -> dict[str, Any] | None:
        run = self.get_model_by_run_id(run_id)
        if run is None:
            return None
        run.set_cards_for_stage(stage_id, list(cards))
        if updated_at is not None:
            run.updated_at = updated_at
        self.save(run)
        return run.to_dict()

    def append_sidebar_event(
        self,
        run_id: str,
        message: str,
        *,
        updated_at: str | None = None,
        limit: int = 5,
    ) -> dict[str, Any] | None:
        run = self.get_model_by_run_id(run_id)
        if run is None:
            return None
        run.append_sidebar_event(message, limit=limit)
        if updated_at is not None:
            run.updated_at = updated_at
        self.save(run)
        return run.to_dict()

    def upsert_card_for_slot(
        self,
        *,
        run_id: str,
        stage_id: str,
        card_type: str,
        generation_revision: int,
        card: Any,
        updated_at: str | None = None,
    ) -> bool:
        run = self.get_model_by_run_id(run_id)
        if run is None or not run.revision_matches(generation_revision):
            return False
        if isinstance(card, ResourceCard):
            model_card = ResourceCard.from_mapping(card.to_dict())
        elif isinstance(card, Mapping):
            model_card = ResourceCard.from_mapping(deepcopy(dict(card)))
        else:
            return False
        if str(model_card.card_type) != card_type:
            return False
        run.upsert_card_for_stage_slot(stage_id, card_type, model_card)
        if updated_at is not None:
            run.updated_at = updated_at
        self.save(run)
        return True

    def mark_terminal_status(
        self,
        *,
        run_id: str,
        status: str,
        updated_at: str | None = None,
    ) -> dict[str, Any] | None:
        run = self.get_model_by_run_id(run_id)
        if run is None:
            return None
        run.status = status
        if status in {"completed", "partial_completed", "failed", "cancelled"}:
            run.cancel_state = "cancelled" if status == "cancelled" else run.cancel_state
        if updated_at is not None:
            run.updated_at = updated_at
        self.save(run)
        return run.to_dict()

    @staticmethod
    def _coerce_run(run: Run | Mapping[str, Any]) -> Run:
        if isinstance(run, Run):
            return Run.from_mapping(run.to_dict())
        return Run.from_mapping(deepcopy(dict(run)))

    @staticmethod
    def _row_values(model: Run) -> tuple[Any, ...]:
        data = model.to_dict()
        return (
            data["run_id"],
            data.get("student_id"),
            data["status"],
            data.get("current_stage"),
            data.get("cancel_state"),
            data.get("generation_revision", 0),
            data.get("idempotency_key"),
            data.get("created_at", ""),
            data.get("updated_at", ""),
            data.get("run_deadline_at"),
            json_dumps(data.get("learner_profile", {})),
            json_dumps(data.get("learning_path", {})),
            json_dumps(data.get("cards_by_stage", {})),
            json_dumps(data.get("stage_slots", {})),
            json_dumps(data.get("sidebar_summary", {})),
            json_dumps(data.get("tutor_state", {})),
            None if data.get("failure") is None else json_dumps(data.get("failure")),
            None
            if data.get("retrieval_snapshot_summary") is None
            else json_dumps(data.get("retrieval_snapshot_summary")),
            None
            if data.get("assessment_summary") is None
            else json_dumps(data.get("assessment_summary")),
            json_dumps(data.get("timeouts", {})),
        )

    @staticmethod
    def _row_to_run(row: Any) -> Run:
        return Run.from_mapping(
            {
                "run_id": row["run_id"],
                "student_id": row["student_id"],
                "status": row["status"],
                "current_stage": row["current_stage"],
                "cancel_state": row["cancel_state"] or "active",
                "generation_revision": row["generation_revision"],
                "idempotency_key": row["idempotency_key"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "run_deadline_at": row["run_deadline_at"],
                "learner_profile": json_loads(row["learner_profile_json"], default={}),
                "learning_path": json_loads(row["learning_path_json"], default={}),
                "cards_by_stage": json_loads(row["cards_by_stage_json"], default={}),
                "stage_slots": json_loads(row["stage_slots_json"], default={}),
                "sidebar_summary": json_loads(row["sidebar_summary_json"], default={}),
                "tutor_state": json_loads(row["tutor_state_json"], default={}),
                "retrieval_snapshot_summary": json_loads(
                    row["retrieval_snapshot_summary_json"], default=None
                ),
                "assessment_summary": json_loads(row["assessment_summary_json"], default=None),
                "timeouts": json_loads(row["timeouts_json"], default={}),
            }
        )
