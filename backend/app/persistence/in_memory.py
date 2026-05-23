from __future__ import annotations

from copy import deepcopy
from typing import Any, Iterable, Mapping

from app.domain.models.resource_card import ResourceCard
from app.domain.models.run import Run
from app.domain.models.run_event import RunEvent


class InMemoryRunRepository:
    def __init__(self, seed_runs: Iterable[Run | Mapping[str, Any]] | None = None) -> None:
        self._runs: dict[str, Run] = {}
        self._idempotency_index: dict[str, str] = {}
        for run in seed_runs or []:
            self.save(run)

    def save(self, run: Run | Mapping[str, Any]) -> Run:
        model = self._coerce_run(run)
        previous = self._runs.get(model.run_id)
        if previous is not None and previous.status == "cancelled":
            return previous
        if previous is not None and previous.cancel_state == "cancelled":
            return previous
        if previous is not None and previous.idempotency_key and previous.idempotency_key != model.idempotency_key:
            self._idempotency_index.pop(previous.idempotency_key, None)

        self._runs[model.run_id] = model
        if model.idempotency_key:
            self._idempotency_index[model.idempotency_key] = model.run_id
        return model

    def get_by_run_id(self, run_id: str) -> dict[str, Any] | None:
        run = self._runs.get(run_id)
        return None if run is None else run.to_dict()

    def get_model_by_run_id(self, run_id: str) -> Run | None:
        run = self._runs.get(run_id)
        return None if run is None else Run.from_mapping(run.to_dict())

    def get_by_idempotency_key(self, idempotency_key: str) -> dict[str, Any] | None:
        run_id = self._idempotency_index.get(idempotency_key)
        if run_id is None:
            return None
        return self.get_by_run_id(run_id)

    def list_all(self) -> list[dict[str, Any]]:
        return [run.to_dict() for run in self._runs.values()]

    def set_cards_for_stage(
        self,
        run_id: str,
        stage_id: str,
        cards: list[dict[str, Any]] | list[Any],
        *,
        updated_at: str | None = None,
    ) -> dict[str, Any] | None:
        run = self._runs.get(run_id)
        if run is None:
            return None

        run.set_cards_for_stage(stage_id, list(cards))
        if updated_at is not None:
            run.updated_at = updated_at
        return run.to_dict()

    def append_sidebar_event(
        self,
        run_id: str,
        message: str,
        *,
        updated_at: str | None = None,
        limit: int = 5,
    ) -> dict[str, Any] | None:
        run = self._runs.get(run_id)
        if run is None:
            return None

        run.append_sidebar_event(message, limit=limit)
        if updated_at is not None:
            run.updated_at = updated_at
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
        run = self._runs.get(run_id)
        if run is None:
            return False
        if not run.revision_matches(generation_revision):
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
        return True

    def mark_terminal_status(
        self,
        *,
        run_id: str,
        status: str,
        updated_at: str | None = None,
    ) -> dict[str, Any] | None:
        run = self._runs.get(run_id)
        if run is None:
            return None

        run.status = status
        if status in {"completed", "partial_completed", "failed", "cancelled"}:
            run.cancel_state = "cancelled" if status == "cancelled" else run.cancel_state
        if updated_at is not None:
            run.updated_at = updated_at
        return run.to_dict()

    def _coerce_run(self, run: Run | Mapping[str, Any]) -> Run:
        if isinstance(run, Run):
            return Run.from_mapping(run.to_dict())
        return Run.from_mapping(deepcopy(dict(run)))


class InMemoryEventRepository:
    def __init__(self, seed_events: Iterable[RunEvent | Mapping[str, Any]] | None = None) -> None:
        self._events_by_run: dict[str, list[RunEvent]] = {}
        for event in seed_events or []:
            self.append(event)

    def append(self, event: RunEvent | Mapping[str, Any]) -> RunEvent:
        model = self._coerce_event(event)
        self._events_by_run.setdefault(model.run_id, []).append(model)
        return model

    def list_by_run_id(
        self,
        run_id: str,
        *,
        after_event_id: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        events = self._events_by_run.get(run_id, [])
        start_index = 0
        if after_event_id:
            for index, event in enumerate(events):
                if event.event_id == after_event_id:
                    start_index = index + 1
                    break

        selected = events[start_index:]
        if limit is not None:
            selected = selected[:limit]
        return [event.to_dict() for event in selected]

    def list_models_by_run_id(
        self,
        run_id: str,
        *,
        after_event_id: str | None = None,
        limit: int | None = None,
    ) -> list[RunEvent]:
        return [
            RunEvent.from_mapping(event)
            for event in self.list_by_run_id(run_id, after_event_id=after_event_id, limit=limit)
        ]

    def _coerce_event(self, event: RunEvent | Mapping[str, Any]) -> RunEvent:
        if isinstance(event, RunEvent):
            return RunEvent.from_mapping(event.to_dict())
        return RunEvent.from_mapping(deepcopy(dict(event)))
