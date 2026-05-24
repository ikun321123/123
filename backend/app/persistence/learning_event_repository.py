from __future__ import annotations

from copy import deepcopy
from typing import Iterable, Mapping

from app.domain.models.learning_event import LearningEvent


class InMemoryLearningEventRepository:
    def __init__(self, seed_events: Iterable[LearningEvent | Mapping[str, object]] | None = None) -> None:
        self._events_by_run: dict[str, list[LearningEvent]] = {}
        for event in seed_events or []:
            self.append(event)

    def append(self, event: LearningEvent | Mapping[str, object]) -> LearningEvent:
        model = self._coerce_event(event)
        self._events_by_run.setdefault(model.run_id, []).append(model)
        return LearningEvent.from_mapping(model.to_dict())

    def list_by_run(self, run_id: str) -> list[LearningEvent]:
        return [
            LearningEvent.from_mapping(event.to_dict())
            for event in self._events_by_run.get(run_id, [])
        ]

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
        filtered = [
            event
            for event in self._events_by_run.get(run_id, [])
            if event.event_type == event_type
        ]
        return [
            LearningEvent.from_mapping(event.to_dict())
            for event in filtered[-limit:]
        ]

    def _coerce_event(self, event: LearningEvent | Mapping[str, object]) -> LearningEvent:
        if isinstance(event, LearningEvent):
            return LearningEvent.from_mapping(event.to_dict())
        return LearningEvent.from_mapping(deepcopy(dict(event)))


LearningEventRepository = InMemoryLearningEventRepository
