from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class RunRecoverySummary:
    repaired_task_ids: list[str]
    resumable_run_ids: list[str]


class RunRecoveryService:
    def __init__(self, *, run_repository, task_repository) -> None:
        self._run_repository = run_repository
        self._task_repository = task_repository

    def recover(self) -> RunRecoverySummary:
        repaired_task_ids: list[str] = []
        resumable_run_ids: list[str] = []

        for run in self._run_repository.list_all():
            status = str(run.get("status") or "")
            if status not in {"queued", "streaming", "cancelling"}:
                continue

            run_id = str(run["run_id"])
            should_resume = False
            for task in self._task_repository.list_by_run(run_id):
                if task.status == "running":
                    task.status = "queued"
                    task.updated_at = task.updated_at or run.get("updated_at") or ""
                    task.error = {"message": "Recovered after process restart"}
                    self._task_repository.save(task)
                    repaired_task_ids.append(task.task_id)
                    should_resume = True
                elif task.status == "queued":
                    should_resume = True

            if should_resume:
                resumable_run_ids.append(run_id)

        return RunRecoverySummary(
            repaired_task_ids=repaired_task_ids,
            resumable_run_ids=resumable_run_ids,
        )
