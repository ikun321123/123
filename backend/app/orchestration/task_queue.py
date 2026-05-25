from __future__ import annotations

import asyncio
import os
from collections import OrderedDict, deque
from datetime import datetime

from app.domain.models.task import QueueTask


def _parse_concurrency(value: str | None) -> int:
    if value is None or not value.strip():
        return 4
    try:
        parsed = int(value)
    except ValueError:
        return 4
    return max(1, parsed)


class TaskQueue:
    def __init__(
        self,
        *,
        task_repository,
        run_repository,
        worker,
        max_concurrency: int | None = None,
    ) -> None:
        self._task_repository = task_repository
        self._run_repository = run_repository
        self._worker = worker
        self._max_concurrency = max_concurrency or _parse_concurrency(
            os.getenv("LLM_MAX_CONCURRENCY")
        )
        self._lock = asyncio.Lock()
        self._running: dict[str, asyncio.Task[None]] = {}
        self._cancelled_runs: set[str] = set()
        self._run_turns: deque[str] = deque()

    async def cancel_run(self, run_id: str) -> None:
        async with self._lock:
            self._cancelled_runs.add(run_id)
            run = self._run_repository.get_model_by_run_id(run_id)
            if run is not None:
                run.cancel_state = "cancelled"
                if str(run.status) not in {"completed", "failed", "cancelled"}:
                    run.status = "cancelled"
                self._run_repository.save(run)

            for task in self._task_repository.list_by_run(run_id):
                if task.status in {"queued", "running"}:
                    task.status = "cancelled"
                    self._task_repository.save(task)

    async def run_until_idle(self) -> None:
        while True:
            self._finalize_blocked_tasks()
            self._finalize_exhausted_tasks()
            await self._dispatch_ready_tasks()
            async with self._lock:
                running = list(self._running.values())
            if not running:
                self._finalize_blocked_tasks()
                self._finalize_exhausted_tasks()
                if not await self._has_pending_tasks():
                    return
                await asyncio.sleep(0)
                continue
            await asyncio.wait(running, return_when=asyncio.FIRST_COMPLETED)

    async def _dispatch_ready_tasks(self) -> None:
        while True:
            async with self._lock:
                capacity = self._max_concurrency - len(self._running)
                if capacity <= 0:
                    return
                candidates = self._select_fair_candidates(limit=capacity)
                if not candidates:
                    return
                for task in candidates:
                    stored = self._task_repository.get(task.task_id)
                    if stored is None or stored.status != "queued":
                        continue
                    stored.status = "running"
                    stored.attempt += 1
                    self._task_repository.save(stored)
                    self._running[stored.task_id] = asyncio.create_task(
                        self._execute_task(stored.task_id)
                    )
            await asyncio.sleep(0)

    async def _execute_task(self, task_id: str) -> None:
        try:
            task = self._task_repository.get(task_id)
            if task is None:
                return
            if self._is_cancelled(task):
                self._mark_cancelled(task)
                return

            result = await self._worker.execute(task)

            current = self._task_repository.get(task_id)
            if current is None:
                return
            if self._is_cancelled(current) or self._is_stale(current):
                self._mark_cancelled(current)
                return

            applied = await self._worker.apply_result(current, result)
            current = self._task_repository.get(task_id) or current
            if not applied:
                self._mark_cancelled(current)
                return

            current.status = "succeeded"
            current.result = dict(result)
            current.error = None
            self._task_repository.save(current)
        except Exception as exc:
            current = self._task_repository.get(task_id)
            if current is None:
                return
            if self._should_retry(current):
                current.status = "queued"
                current.error = {"message": str(exc)}
                self._task_repository.save(current)
                return
            if self._deadline_expired(current):
                current.status = "timed_out"
            else:
                current.status = "failed"
            current.error = {"message": str(exc)}
            self._task_repository.save(current)
        finally:
            async with self._lock:
                self._running.pop(task_id, None)

    async def _has_pending_tasks(self) -> bool:
        return any(
            task.status == "queued" and task.attempt < task.max_attempts
            for run_id in self._all_run_ids()
            for task in self._task_repository.list_by_run(run_id)
        )

    def _finalize_blocked_tasks(self) -> None:
        changed = True
        while changed:
            changed = False
            for run_id in self._all_run_ids():
                for task in self._task_repository.list_by_run(run_id):
                    if task.status != "queued":
                        continue
                    blocked_status = self._blocked_dependency_status(task)
                    if blocked_status is None:
                        continue
                    task.status = blocked_status
                    task.error = {
                        "message": "Task became unrunnable because a dependency did not succeed."
                    }
                    self._task_repository.save(task)
                    changed = True

    def _finalize_exhausted_tasks(self) -> None:
        for run_id in self._all_run_ids():
            for task in self._task_repository.list_by_run(run_id):
                if task.status != "queued":
                    continue
                if task.attempt < task.max_attempts:
                    continue
                task.status = "timed_out" if self._deadline_expired(task) else "failed"
                task.error = {
                    "message": "Task exhausted all retry attempts and can no longer be resumed."
                }
                self._task_repository.save(task)

    def _all_run_ids(self) -> list[str]:
        return [run["run_id"] for run in self._run_repository.list_all()]

    def _select_fair_candidates(self, *, limit: int) -> list[QueueTask]:
        runnable = self._task_repository.list_runnable_tasks()
        if not runnable:
            return []

        grouped: OrderedDict[str, list[QueueTask]] = OrderedDict()
        for task in runnable:
            if self._is_cancelled(task):
                self._mark_cancelled(task)
                continue
            grouped.setdefault(task.run_id, []).append(task)

        self._sync_run_turns(grouped.keys())
        selected: list[QueueTask] = []
        while grouped and len(selected) < limit:
            rotations = 0
            dispatched = False
            while rotations < len(self._run_turns) and len(selected) < limit:
                run_id = self._run_turns[0]
                self._run_turns.rotate(-1)
                rotations += 1
                tasks = grouped.get(run_id)
                if not tasks:
                    continue
                selected.append(tasks.pop(0))
                dispatched = True
                if not tasks:
                    grouped.pop(run_id, None)
                break
            if not dispatched:
                break
        return selected

    def _sync_run_turns(self, run_ids) -> None:
        active_run_ids = list(OrderedDict.fromkeys(run_ids))
        if not active_run_ids:
            self._run_turns.clear()
            return

        active_set = set(active_run_ids)
        self._run_turns = deque(run_id for run_id in self._run_turns if run_id in active_set)
        known = set(self._run_turns)
        for run_id in active_run_ids:
            if run_id not in known:
                self._run_turns.append(run_id)

    def _should_retry(self, task: QueueTask) -> bool:
        if task.attempt >= task.max_attempts:
            return False
        if self._deadline_expired(task):
            return False
        if self._is_cancelled(task):
            return False
        return True

    def _deadline_expired(self, task: QueueTask) -> bool:
        run = self._run_repository.get_model_by_run_id(task.run_id)
        if run is None or not run.run_deadline_at:
            return False
        try:
            return datetime.fromisoformat(run.run_deadline_at) <= datetime.now(
                datetime.fromisoformat(run.run_deadline_at).tzinfo
            )
        except ValueError:
            return False

    def _is_stale(self, task: QueueTask) -> bool:
        run = self._run_repository.get_model_by_run_id(task.run_id)
        if run is None:
            return True
        return not run.revision_matches(task.generation_revision)

    def _is_cancelled(self, task: QueueTask) -> bool:
        if task.run_id in self._cancelled_runs:
            return True
        run = self._run_repository.get_model_by_run_id(task.run_id)
        if run is None:
            return True
        return str(run.cancel_state) == "cancelled" or str(run.status) == "cancelled"

    def _mark_cancelled(self, task: QueueTask) -> None:
        current = self._task_repository.get(task.task_id) or task
        current.status = "cancelled"
        self._task_repository.save(current)

    def _blocked_dependency_status(self, task: QueueTask) -> str | None:
        for dependency_id in task.depends_on:
            dependency = self._task_repository.get(dependency_id)
            if dependency is None:
                continue
            if dependency.status == "cancelled":
                return "cancelled"
            if dependency.status in {"failed", "timed_out"}:
                return "failed"
        return None
