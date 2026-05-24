from __future__ import annotations

from contextlib import closing
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable, Mapping

from app.domain.models import QueueTask
from app.persistence.sqlite_utils import connect, ensure_schema, json_dumps, json_loads


def build_task_dedupe_key(
    *,
    run_id: str,
    generation_revision: int,
    stage_id: str,
    task_type: str,
    target_card_type: str | None,
) -> str:
    normalized_target = target_card_type if target_card_type is not None else "__none__"
    return f"{run_id}:{generation_revision}:{stage_id}:{task_type}:{normalized_target}"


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


class SqliteTaskRepository:
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        ensure_schema(self._db_path)

    def save(self, task: QueueTask | Mapping[str, Any]) -> QueueTask:
        model = self._coerce_task(task)
        dedupe_key = build_task_dedupe_key(
            run_id=model.run_id,
            generation_revision=model.generation_revision,
            stage_id=model.stage_id,
            task_type=model.task_type,
            target_card_type=model.target_card_type,
        )
        with closing(connect(self._db_path)) as connection:
            with connection:
                connection.execute(
                    """
                INSERT INTO queue_tasks (
                    task_id,
                    run_id,
                    task_type,
                    stage_id,
                    target_card_type,
                    generation_revision,
                    snapshot_id,
                    status,
                    attempt,
                    max_attempts,
                    created_at,
                    updated_at,
                    depends_on_json,
                    payload_json,
                    result_json,
                    error_json,
                    dedupe_key
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id) DO UPDATE SET
                    run_id = excluded.run_id,
                    task_type = excluded.task_type,
                    stage_id = excluded.stage_id,
                    target_card_type = excluded.target_card_type,
                    generation_revision = excluded.generation_revision,
                    snapshot_id = excluded.snapshot_id,
                    status = excluded.status,
                    attempt = excluded.attempt,
                    max_attempts = excluded.max_attempts,
                    created_at = excluded.created_at,
                    updated_at = excluded.updated_at,
                    depends_on_json = excluded.depends_on_json,
                    payload_json = excluded.payload_json,
                    result_json = excluded.result_json,
                    error_json = excluded.error_json,
                    dedupe_key = excluded.dedupe_key
                """,
                (
                    model.task_id,
                    model.run_id,
                    model.task_type,
                    model.stage_id,
                    model.target_card_type,
                    model.generation_revision,
                    model.snapshot_id,
                    model.status,
                    model.attempt,
                    model.max_attempts,
                    model.created_at,
                    model.updated_at,
                    json_dumps(model.depends_on),
                    json_dumps(model.payload),
                    None if model.result is None else json_dumps(model.result),
                    None if model.error is None else json_dumps(model.error),
                    dedupe_key,
                ),
                )
        return QueueTask.from_mapping(model.to_dict())

    def get(self, task_id: str) -> QueueTask | None:
        with closing(connect(self._db_path)) as connection:
            row = connection.execute(
                """
                SELECT
                    task_id,
                    run_id,
                    task_type,
                    stage_id,
                    target_card_type,
                    generation_revision,
                    snapshot_id,
                    status,
                    attempt,
                    max_attempts,
                    created_at,
                    updated_at,
                    depends_on_json,
                    payload_json,
                    result_json,
                    error_json
                FROM queue_tasks
                WHERE task_id = ?
                """,
                (task_id,),
            ).fetchone()
        return None if row is None else self._row_to_task(row)

    def list_by_run(self, run_id: str) -> list[QueueTask]:
        with closing(connect(self._db_path)) as connection:
            rows = connection.execute(
                """
                SELECT
                    task_id,
                    run_id,
                    task_type,
                    stage_id,
                    target_card_type,
                    generation_revision,
                    snapshot_id,
                    status,
                    attempt,
                    max_attempts,
                    created_at,
                    updated_at,
                    depends_on_json,
                    payload_json,
                    result_json,
                    error_json
                FROM queue_tasks
                WHERE run_id = ?
                ORDER BY created_at, task_id
                """,
                (run_id,),
            ).fetchall()
        return [self._row_to_task(row) for row in rows]

    def list_runnable_tasks(self, *, limit: int | None = None) -> list[QueueTask]:
        runnable: list[QueueTask] = []
        for task in self._list_all():
            if task.status != "queued":
                continue
            if task.attempt >= task.max_attempts:
                continue
            if not self._dependencies_satisfied(task):
                continue
            runnable.append(task)

        runnable.sort(key=lambda task: (task.created_at, task.task_id))
        if limit is not None:
            runnable = runnable[:limit]
        return [QueueTask.from_mapping(task.to_dict()) for task in runnable]

    def find_duplicate(
        self,
        *,
        run_id: str,
        generation_revision: int,
        stage_id: str,
        task_type: str,
        target_card_type: str | None,
    ) -> QueueTask | None:
        dedupe_key = build_task_dedupe_key(
            run_id=run_id,
            generation_revision=generation_revision,
            stage_id=stage_id,
            task_type=task_type,
            target_card_type=target_card_type,
        )
        with closing(connect(self._db_path)) as connection:
            row = connection.execute(
                """
                SELECT
                    task_id,
                    run_id,
                    task_type,
                    stage_id,
                    target_card_type,
                    generation_revision,
                    snapshot_id,
                    status,
                    attempt,
                    max_attempts,
                    created_at,
                    updated_at,
                    depends_on_json,
                    payload_json,
                    result_json,
                    error_json
                FROM queue_tasks
                WHERE dedupe_key = ?
                """,
                (dedupe_key,),
            ).fetchone()
        return None if row is None else self._row_to_task(row)

    def _list_all(self) -> list[QueueTask]:
        with closing(connect(self._db_path)) as connection:
            rows = connection.execute(
                """
                SELECT
                    task_id,
                    run_id,
                    task_type,
                    stage_id,
                    target_card_type,
                    generation_revision,
                    snapshot_id,
                    status,
                    attempt,
                    max_attempts,
                    created_at,
                    updated_at,
                    depends_on_json,
                    payload_json,
                    result_json,
                    error_json
                FROM queue_tasks
                """
            ).fetchall()
        return [self._row_to_task(row) for row in rows]

    def _dependencies_satisfied(self, task: QueueTask) -> bool:
        for dependency_id in task.depends_on:
            dependency = self.get(dependency_id)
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
    def _coerce_task(task: QueueTask | Mapping[str, Any]) -> QueueTask:
        if isinstance(task, QueueTask):
            return QueueTask.from_mapping(task.to_dict())
        return QueueTask.from_mapping(deepcopy(dict(task)))

    @staticmethod
    def _row_to_task(row: Any) -> QueueTask:
        return QueueTask.from_mapping(
            {
                "task_id": row["task_id"],
                "run_id": row["run_id"],
                "task_type": row["task_type"],
                "stage_id": row["stage_id"],
                "target_card_type": row["target_card_type"],
                "generation_revision": row["generation_revision"],
                "snapshot_id": row["snapshot_id"],
                "status": row["status"],
                "attempt": row["attempt"],
                "max_attempts": row["max_attempts"],
                "depends_on": json_loads(row["depends_on_json"], default=[]),
                "payload": json_loads(row["payload_json"], default={}),
                "result": json_loads(row["result_json"], default=None),
                "error": json_loads(row["error_json"], default=None),
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
        )
