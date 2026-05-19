from __future__ import annotations

from copy import deepcopy
from typing import Any, Iterable, Mapping

from app.domain.models import QueueTask


class InMemoryTaskRepository:
    def __init__(self, seed_tasks: Iterable[QueueTask | Mapping[str, Any]] | None = None) -> None:
        self._tasks: dict[str, QueueTask] = {}
        self._dedupe_index: dict[tuple[str, int, str, str, str | None], str] = {}
        for task in seed_tasks or []:
            self.save(task)

    def save(self, task: QueueTask | Mapping[str, Any]) -> QueueTask:
        model = self._coerce_task(task)
        previous = self._tasks.get(model.task_id)
        if previous is not None:
            old_key = self._dedupe_key(previous)
            if old_key != self._dedupe_key(model):
                self._dedupe_index.pop(old_key, None)
        self._tasks[model.task_id] = model
        self._dedupe_index[self._dedupe_key(model)] = model.task_id
        return QueueTask.from_mapping(model.to_dict())

    def get(self, task_id: str) -> QueueTask | None:
        task = self._tasks.get(task_id)
        return None if task is None else QueueTask.from_mapping(task.to_dict())

    def list_by_run(self, run_id: str) -> list[QueueTask]:
        return [
            QueueTask.from_mapping(task.to_dict())
            for task in self._tasks.values()
            if task.run_id == run_id
        ]

    def list_runnable_tasks(self, *, limit: int | None = None) -> list[QueueTask]:
        runnable: list[QueueTask] = []
        for task in self._tasks.values():
            if task.status != "queued":
                continue
            if task.attempt >= task.max_attempts:
                continue
            if not self._dependencies_satisfied(task):
                continue
            runnable.append(QueueTask.from_mapping(task.to_dict()))

        runnable.sort(key=lambda task: (task.created_at, task.task_id))
        if limit is not None:
            runnable = runnable[:limit]
        return runnable

    def find_duplicate(
        self,
        *,
        run_id: str,
        generation_revision: int,
        stage_id: str,
        task_type: str,
        target_card_type: str | None,
    ) -> QueueTask | None:
        task_id = self._dedupe_index.get(
            (run_id, generation_revision, stage_id, task_type, target_card_type)
        )
        if task_id is None:
            return None
        return self.get(task_id)

    def _dependencies_satisfied(self, task: QueueTask) -> bool:
        for dependency_id in task.depends_on:
            dependency = self._tasks.get(dependency_id)
            if dependency is None:
                return False
            if dependency.run_id != task.run_id:
                return False
            if dependency.generation_revision != task.generation_revision:
                return False
            if dependency.status != "succeeded":
                return False
        return True

    @staticmethod
    def _dedupe_key(task: QueueTask) -> tuple[str, int, str, str, str | None]:
        return (
            task.run_id,
            task.generation_revision,
            task.stage_id,
            task.task_type,
            task.target_card_type,
        )

    @staticmethod
    def _coerce_task(task: QueueTask | Mapping[str, Any]) -> QueueTask:
        if isinstance(task, QueueTask):
            return QueueTask.from_mapping(task.to_dict())
        return QueueTask.from_mapping(deepcopy(dict(task)))
