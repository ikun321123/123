# Run Persistence Management Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add SQLite-backed persistent storage and restart recovery for run/task/event state without breaking the current in-memory development and test flow.

**Architecture:** Introduce repository protocols plus parallel in-memory and SQLite implementations, switch `DependencyContainer` to configurable storage selection, and add an explicit startup recovery flow that repairs persisted queue state and resumes queue-mode runs through existing orchestrator semantics. The implementation stays conservative by preserving current application and orchestration entry points while tightening lifecycle boundaries and test coverage.

**Tech Stack:** FastAPI, Python `sqlite3`, Python `unittest`, existing domain dataclasses, current task queue/orchestrator stack

---

## File Structure

**Backend files to create**
- `backend/app/persistence/protocols.py`
- `backend/app/persistence/sqlite_utils.py`
- `backend/app/persistence/sqlite_run_repository.py`
- `backend/app/persistence/sqlite_event_repository.py`
- `backend/app/persistence/sqlite_task_repository.py`
- `backend/app/persistence/sqlite_retrieval_snapshot_repository.py`
- `backend/app/persistence/sqlite_learning_event_repository.py`
- `backend/app/application/run_recovery_service.py`
- `backend/tests/test_sqlite_run_repository.py`
- `backend/tests/test_sqlite_event_repository.py`
- `backend/tests/test_sqlite_task_repository.py`
- `backend/tests/test_sqlite_retrieval_snapshot_repository.py`
- `backend/tests/test_sqlite_learning_event_repository.py`
- `backend/tests/test_run_recovery_service.py`
- `backend/tests/test_app_startup_recovery.py`

**Backend files to modify**
- `backend/app/persistence/__init__.py`
- `backend/app/persistence/learning_event_repository.py`
- `backend/app/persistence/task_repository.py`
- `backend/app/persistence/retrieval_snapshot_repository.py`
- `backend/app/persistence/in_memory.py`
- `backend/app/dependencies.py`
- `backend/app/main.py`
- `backend/app/orchestration/demo_orchestrator.py`
- `backend/tests/test_task_repository.py`
- `backend/tests/test_task_queue.py`
- `backend/tests/test_learning_event_repository.py`
- `backend/tests/test_retrieval_snapshot_repository.py`
- `backend/tests/smoke_check.py`
- `backend/tests/health.regression-1.py`
- `backend/README.md`

**Primary responsibilities**
- `protocols.py`: repository interfaces shared by in-memory and SQLite implementations
- `sqlite_utils.py`: connection factory, PRAGMA setup, schema creation, JSON helpers
- `sqlite_*_repository.py`: one focused SQLite repository per aggregate/event family
- `run_recovery_service.py`: repair persisted queue state and compute resume targets
- `dependencies.py`: storage-mode switching, explicit startup hook wiring, repository protocol adoption
- `main.py`: register recovery startup without import-time side effects

## Data Flow Diagrams

### Startup Recovery

```text
app startup
   |
   +--> container.startup()
           |
           +--> init sqlite schema
           +--> recover non-terminal runs
           +--> normalize running tasks -> queued
           +--> collect resumable run_ids
           +--> orchestrator.resume_run(run_id)
                   |
                   +--> existing queue-mode path
                           |
                           +--> task_queue.run_until_idle()
```

### Storage Selection

```text
DependencyContainer()
   |
   +--> read APP_STORAGE_MODE
           |
           +--> memory -> in-memory repositories
           |
           +--> sqlite -> sqlite connection factory + sqlite repositories
```

### SQLite Task Dedupe

```text
QueueTask input
   |
   +--> normalize target_card_type
   +--> build dedupe_key
   +--> INSERT/UPDATE queue_tasks
   +--> find_duplicate() queries by dedupe_key
```

## Task 1: Add repository protocols and clean in-memory naming

**Files:**
- Create: `backend/app/persistence/protocols.py`
- Modify: `backend/app/persistence/learning_event_repository.py`
- Modify: `backend/app/persistence/__init__.py`
- Modify: `backend/app/dependencies.py`
- Modify: `backend/app/orchestration/demo_orchestrator.py`

- [ ] **Step 1: Write the failing protocol/import test**

```python
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.persistence import InMemoryLearningEventRepository
from app.persistence.protocols import LearningEventRepositoryProtocol, RunRepositoryProtocol


class TestPersistenceProtocols(unittest.TestCase):
    def test_in_memory_learning_event_repository_is_explicitly_named(self) -> None:
        repo = InMemoryLearningEventRepository()
        self.assertIsInstance(repo, LearningEventRepositoryProtocol)

    def test_run_repository_protocol_is_runtime_checkable(self) -> None:
        from app.persistence.in_memory import InMemoryRunRepository

        self.assertIsInstance(InMemoryRunRepository(), RunRepositoryProtocol)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./.venv/Scripts/python -m unittest tests.test_persistence_protocols`
Expected: `ImportError` or `AttributeError` because protocols / renamed repository do not exist yet

- [ ] **Step 3: Add the protocol layer and explicit in-memory repository naming**

```python
from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from app.domain.models import QueueTask, RetrievalSnapshot, Run
from app.domain.models.learning_event import LearningEvent
from app.domain.models.run_event import RunEvent


@runtime_checkable
class RunRepositoryProtocol(Protocol):
    def save(self, run: Run | dict[str, Any]) -> Run: ...
    def get_by_run_id(self, run_id: str) -> dict[str, Any] | None: ...
    def get_model_by_run_id(self, run_id: str) -> Run | None: ...
    def get_by_idempotency_key(self, idempotency_key: str) -> dict[str, Any] | None: ...
    def list_all(self) -> list[dict[str, Any]]: ...


@runtime_checkable
class RunEventRepositoryProtocol(Protocol):
    def append(self, event: RunEvent | dict[str, Any]) -> RunEvent: ...
    def list_by_run_id(
        self,
        run_id: str,
        *,
        after_event_id: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]: ...


@runtime_checkable
class TaskRepositoryProtocol(Protocol):
    def save(self, task: QueueTask | dict[str, Any]) -> QueueTask: ...
    def get(self, task_id: str) -> QueueTask | None: ...
    def list_by_run(self, run_id: str) -> list[QueueTask]: ...
    def list_runnable_tasks(self, *, limit: int | None = None) -> list[QueueTask]: ...
    def find_duplicate(
        self,
        *,
        run_id: str,
        generation_revision: int,
        stage_id: str,
        task_type: str,
        target_card_type: str | None,
    ) -> QueueTask | None: ...


@runtime_checkable
class RetrievalSnapshotRepositoryProtocol(Protocol):
    def save(self, snapshot: RetrievalSnapshot | dict[str, Any]) -> RetrievalSnapshot: ...
    def get(self, snapshot_id: str) -> RetrievalSnapshot | None: ...


@runtime_checkable
class LearningEventRepositoryProtocol(Protocol):
    def append(self, event: LearningEvent | dict[str, object]) -> LearningEvent: ...
    def list_by_run(self, run_id: str) -> list[LearningEvent]: ...
    def list_recent_practice(self, run_id: str, limit: int = 5) -> list[LearningEvent]: ...
    def list_recent_feedback(self, run_id: str, limit: int = 5) -> list[LearningEvent]: ...
```

- [ ] **Step 4: Update in-memory naming with compatibility alias**

```python
class InMemoryLearningEventRepository:
    ...


LearningEventRepository = InMemoryLearningEventRepository
```

- [ ] **Step 5: Point dependency/orchestrator type hints at protocols**

```python
from app.persistence.protocols import (
    LearningEventRepositoryProtocol,
    RetrievalSnapshotRepositoryProtocol,
    RunEventRepositoryProtocol,
    RunRepositoryProtocol,
    TaskRepositoryProtocol,
)
```

- [ ] **Step 6: Run test to verify it passes**

Run: `./.venv/Scripts/python -m unittest tests.test_persistence_protocols`
Expected: `OK`

- [ ] **Step 7: Commit**

```bash
git add backend/app/persistence/protocols.py backend/app/persistence/learning_event_repository.py backend/app/persistence/__init__.py backend/app/dependencies.py backend/app/orchestration/demo_orchestrator.py backend/tests/test_persistence_protocols.py
git commit -m "refactor: add persistence repository protocols"
```

## Task 2: Add shared SQLite infrastructure and schema initialization

**Files:**
- Create: `backend/app/persistence/sqlite_utils.py`
- Modify: `backend/tests/health.regression-1.py`

- [ ] **Step 1: Write the failing schema initialization test**

```python
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.persistence.sqlite_utils import ensure_schema


class TestSqliteUtils(unittest.TestCase):
    def test_ensure_schema_creates_all_required_tables(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "app.db"
            ensure_schema(db_path)

            connection = sqlite3.connect(db_path)
            try:
                names = {
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table'"
                    ).fetchall()
                }
            finally:
                connection.close()

        self.assertTrue(
            {"runs", "run_events", "queue_tasks", "retrieval_snapshots", "learning_events"}.issubset(names)
        )


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./.venv/Scripts/python -m unittest tests.test_sqlite_utils`
Expected: `ModuleNotFoundError` for `sqlite_utils`

- [ ] **Step 3: Implement SQLite helper module**

```python
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


def _configure_connection(connection: sqlite3.Connection) -> sqlite3.Connection:
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA busy_timeout=5000")
    return connection


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return _configure_connection(sqlite3.connect(str(db_path)))


def json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def json_loads(value: str | None, *, default: Any) -> Any:
    if value is None:
        return default
    return json.loads(value)


def ensure_schema(db_path: Path) -> None:
    with connect(db_path) as connection:
        connection.executescript(
            '''
            CREATE TABLE IF NOT EXISTS runs (...);
            CREATE TABLE IF NOT EXISTS run_events (...);
            CREATE TABLE IF NOT EXISTS queue_tasks (...);
            CREATE TABLE IF NOT EXISTS retrieval_snapshots (...);
            CREATE TABLE IF NOT EXISTS learning_events (...);
            CREATE INDEX IF NOT EXISTS idx_runs_updated_at ON runs(updated_at DESC);
            '''
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./.venv/Scripts/python -m unittest tests.test_sqlite_utils`
Expected: `OK`

- [ ] **Step 5: Commit**

```bash
git add backend/app/persistence/sqlite_utils.py backend/tests/test_sqlite_utils.py
git commit -m "feat: add sqlite persistence schema helpers"
```

## Task 3: Implement SQLite task repository with dedupe-key semantics

**Files:**
- Create: `backend/app/persistence/sqlite_task_repository.py`
- Modify: `backend/app/persistence/task_repository.py`
- Modify: `backend/tests/test_task_repository.py`
- Create: `backend/tests/test_sqlite_task_repository.py`

- [ ] **Step 1: Write the failing SQLite dedupe test for `target_card_type=None`**

```python
def test_find_duplicate_treats_none_target_card_type_as_same_slot(self) -> None:
    repo = SqliteTaskRepository(self.db_path)
    repo.save(
        QueueTask(
            task_id="task_1",
            run_id="run_1",
            task_type="planning_task",
            stage_id="stage_1_foundation",
            target_card_type=None,
            generation_revision=1,
            snapshot_id="snapshot_a",
            status="queued",
            attempt=0,
            max_attempts=2,
            depends_on=[],
            payload={},
            result=None,
            error=None,
            created_at="t1",
            updated_at="t1",
        )
    )

    duplicate = repo.find_duplicate(
        run_id="run_1",
        generation_revision=1,
        stage_id="stage_1_foundation",
        task_type="planning_task",
        target_card_type=None,
    )

    assert duplicate is not None
    assert duplicate.task_id == "task_1"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./.venv/Scripts/python -m unittest tests.test_sqlite_task_repository`
Expected: `ModuleNotFoundError` for `SqliteTaskRepository`

- [ ] **Step 3: Add shared dedupe-key helper to task repository module**

```python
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
```

- [ ] **Step 4: Implement the SQLite task repository**

```python
class SqliteTaskRepository:
    def __init__(self, db_path: Path) -> None:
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
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO queue_tasks (...)
                VALUES (...)
                ON CONFLICT(task_id) DO UPDATE SET ...
                """,
                (..., dedupe_key),
            )
        return QueueTask.from_mapping(model.to_dict())
```

- [ ] **Step 5: Expand task repository contract coverage**

```python
def test_sqlite_repository_returns_copy_not_live_reference(self) -> None:
    ...
```

- [ ] **Step 6: Run focused task repository tests**

Run: `./.venv/Scripts/python -m unittest tests.test_task_repository tests.test_sqlite_task_repository`
Expected: `OK`

- [ ] **Step 7: Commit**

```bash
git add backend/app/persistence/task_repository.py backend/app/persistence/sqlite_task_repository.py backend/tests/test_task_repository.py backend/tests/test_sqlite_task_repository.py
git commit -m "feat: add sqlite task repository"
```

## Task 4: Implement SQLite run/event/snapshot/learning-event repositories

**Files:**
- Create: `backend/app/persistence/sqlite_run_repository.py`
- Create: `backend/app/persistence/sqlite_event_repository.py`
- Create: `backend/app/persistence/sqlite_retrieval_snapshot_repository.py`
- Create: `backend/app/persistence/sqlite_learning_event_repository.py`
- Modify: `backend/app/persistence/in_memory.py`
- Modify: `backend/app/persistence/retrieval_snapshot_repository.py`
- Modify: `backend/app/persistence/learning_event_repository.py`
- Create: `backend/tests/test_sqlite_run_repository.py`
- Create: `backend/tests/test_sqlite_event_repository.py`
- Create: `backend/tests/test_sqlite_retrieval_snapshot_repository.py`
- Create: `backend/tests/test_sqlite_learning_event_repository.py`

- [ ] **Step 1: Write the failing run repository round-trip test**

```python
def test_sqlite_run_repository_round_trips_nested_run_state(self) -> None:
    repo = SqliteRunRepository(self.db_path)
    run = Run.from_mapping(
        {
            "run_id": "run_1",
            "status": "streaming",
            "current_stage": "stage_1_foundation",
            "generation_revision": 2,
            "learner_profile": {"goal": "trees"},
            "cards_by_stage": {},
            "stage_slots": {},
            "sidebar_summary": {"latest_key_events": ["started"]},
            "tutor_state": {"in_flight": False},
            "cancel_state": "active",
            "created_at": "2026-05-24T00:00:00+00:00",
            "updated_at": "2026-05-24T00:01:00+00:00",
        }
    )
    repo.save(run)
    loaded = repo.get_model_by_run_id("run_1")
    assert loaded is not None
    assert loaded.generation_revision == 2
    assert loaded.sidebar_summary["latest_key_events"] == ["started"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./.venv/Scripts/python -m unittest tests.test_sqlite_run_repository`
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement SQLite repositories minimally**

```python
class SqliteRunRepository:
    ...

class SqliteRunEventRepository:
    ...

class SqliteRetrievalSnapshotRepository:
    ...

class SqliteLearningEventRepository:
    ...
```

- [ ] **Step 4: Add contract tests for copies, ordering, and cursor semantics**

```python
def test_sqlite_event_repository_lists_events_after_cursor_in_order(self) -> None:
    ...

def test_sqlite_learning_event_repository_recent_feedback_matches_in_memory_contract(self) -> None:
    ...
```

- [ ] **Step 5: Run focused repository tests**

Run: `./.venv/Scripts/python -m unittest tests.test_sqlite_run_repository tests.test_sqlite_event_repository tests.test_sqlite_retrieval_snapshot_repository tests.test_sqlite_learning_event_repository tests.test_learning_event_repository tests.test_retrieval_snapshot_repository`
Expected: `OK`

- [ ] **Step 6: Commit**

```bash
git add backend/app/persistence/sqlite_run_repository.py backend/app/persistence/sqlite_event_repository.py backend/app/persistence/sqlite_retrieval_snapshot_repository.py backend/app/persistence/sqlite_learning_event_repository.py backend/app/persistence/in_memory.py backend/app/persistence/retrieval_snapshot_repository.py backend/app/persistence/learning_event_repository.py backend/tests/test_sqlite_run_repository.py backend/tests/test_sqlite_event_repository.py backend/tests/test_sqlite_retrieval_snapshot_repository.py backend/tests/test_sqlite_learning_event_repository.py
git commit -m "feat: add sqlite persistence repositories"
```

## Task 5: Add recovery service and orchestrator resume entrypoint

**Files:**
- Create: `backend/app/application/run_recovery_service.py`
- Modify: `backend/app/orchestration/demo_orchestrator.py`
- Create: `backend/tests/test_run_recovery_service.py`
- Modify: `backend/tests/test_task_queue.py`

- [ ] **Step 1: Write the failing recovery-service test**

```python
def test_recovery_moves_running_tasks_back_to_queued_and_returns_run_id(self) -> None:
    run_repository = SqliteRunRepository(self.db_path)
    task_repository = SqliteTaskRepository(self.db_path)
    run_repository.save(_make_streaming_run("run_1"))
    task_repository.save(_make_running_task("task_1", "run_1"))

    service = RunRecoveryService(
        run_repository=run_repository,
        task_repository=task_repository,
    )

    summary = service.recover()

    self.assertEqual(summary.resumable_run_ids, ["run_1"])
    repaired = task_repository.get("task_1")
    self.assertIsNotNone(repaired)
    assert repaired is not None
    self.assertEqual(repaired.status, "queued")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./.venv/Scripts/python -m unittest tests.test_run_recovery_service`
Expected: `ModuleNotFoundError` or missing `RunRecoveryService`

- [ ] **Step 3: Implement the recovery service minimally**

```python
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
        ...
        return RunRecoverySummary(
            repaired_task_ids=repaired_task_ids,
            resumable_run_ids=resumable_run_ids,
        )
```

- [ ] **Step 4: Add orchestrator resume entrypoint**

```python
async def resume_run(self, run_id: str) -> None:
    run = self._run_repository.get_model_by_run_id(run_id)
    if run is None:
        return
    if self._task_queue is None or self._task_repository is None:
        return
    if self._task_repository.list_by_run(run_id):
        await self._task_queue.run_until_idle()
        return
    await self._advance_run_via_queue(run_id)
```

- [ ] **Step 5: Extend queue tests with recovery-resume behavior**

```python
async def test_resume_run_drains_existing_persisted_task_graph(self) -> None:
    ...
```

- [ ] **Step 6: Run recovery and queue tests**

Run: `./.venv/Scripts/python -m unittest tests.test_run_recovery_service tests.test_task_queue`
Expected: `OK`

- [ ] **Step 7: Commit**

```bash
git add backend/app/application/run_recovery_service.py backend/app/orchestration/demo_orchestrator.py backend/tests/test_run_recovery_service.py backend/tests/test_task_queue.py
git commit -m "feat: add run recovery and resume flow"
```

## Task 6: Switch `DependencyContainer` and app lifecycle to configurable SQLite startup

**Files:**
- Modify: `backend/app/dependencies.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_app_startup_recovery.py`
- Modify: `backend/tests/smoke_check.py`
- Modify: `backend/tests/health.regression-1.py`

- [ ] **Step 1: Write the failing startup lifecycle test**

```python
from fastapi.testclient import TestClient

def test_startup_triggers_recovery_but_import_does_not(self) -> None:
    app = create_app()
    with TestClient(app):
        pass
    self.assertEqual(recovery_spy.calls, ["startup"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./.venv/Scripts/python -m unittest tests.test_app_startup_recovery`
Expected: `AssertionError` because no startup recovery hook exists yet

- [ ] **Step 3: Add storage-mode switching and explicit startup**

```python
class DependencyContainer:
    def __init__(self, *, storage_mode: str | None = None, sqlite_path: Path | None = None) -> None:
        self.storage_mode = storage_mode or os.getenv("APP_STORAGE_MODE", "sqlite")
        ...

    async def startup(self) -> None:
        if self.storage_mode != "sqlite":
            return
        summary = self.run_recovery_service.recover()
        for run_id in summary.resumable_run_ids:
            await self.orchestrator.resume_run(run_id)
```

- [ ] **Step 4: Register startup hook in `create_app()`**

```python
@app.on_event("startup")
async def _startup() -> None:
    await container.startup()
```

- [ ] **Step 5: Keep smoke/regression scripts explicit**

```python
asyncio.run(container.startup())
```

- [ ] **Step 6: Run lifecycle tests**

Run: `./.venv/Scripts/python -m unittest tests.test_app_startup_recovery tests.health.regression-1`
Expected: `OK`

- [ ] **Step 7: Commit**

```bash
git add backend/app/dependencies.py backend/app/main.py backend/tests/test_app_startup_recovery.py backend/tests/smoke_check.py backend/tests/health.regression-1.py
git commit -m "feat: wire sqlite startup recovery"
```

## Task 7: Run end-to-end verification and document storage mode

**Files:**
- Modify: `backend/README.md`

- [ ] **Step 1: Add backend README storage documentation**

```md
## Persistence modes

- `APP_STORAGE_MODE=sqlite` uses `APP_SQLITE_PATH` and enables startup recovery.
- `APP_STORAGE_MODE=memory` keeps the previous in-memory behavior for fast tests and local debugging.
```

- [ ] **Step 2: Run focused backend verification**

Run: `./.venv/Scripts/python -m unittest tests.test_persistence_protocols tests.test_sqlite_utils tests.test_task_repository tests.test_sqlite_task_repository tests.test_sqlite_run_repository tests.test_sqlite_event_repository tests.test_sqlite_retrieval_snapshot_repository tests.test_sqlite_learning_event_repository tests.test_run_recovery_service tests.test_app_startup_recovery`
Expected: `OK`

- [ ] **Step 3: Run integration regression**

Run: `./.venv/Scripts/python -m unittest tests.test_task_queue tests.test_runs_controller tests.test_run_list_reader tests.test_orchestrator_retrieval_snapshot tests.test_followup_snapshot_refresh tests.test_learning_event_repository tests.test_retrieval_snapshot_repository`
Expected: `OK`

- [ ] **Step 4: Run smoke check**

Run: `./.venv/Scripts/python tests/smoke_check.py`
Expected: prints `SMOKE_OK` and a run id

- [ ] **Step 5: Commit**

```bash
git add backend/README.md
git commit -m "docs: describe sqlite run persistence"
```

## Spec Coverage Check

- SQLite schema and repositories: Tasks 2, 3, 4
- Repository protocols and storage switching: Tasks 1, 6
- Startup recovery and queue resume: Tasks 5, 6
- Lifecycle/import boundary: Task 6
- Contract and recovery tests: Tasks 1 through 7
- README/docs: Task 7

## Placeholder Scan

- No `TODO` / `TBD`
- Each task includes concrete files, tests, commands, and expected results
- Recovery, startup, dedupe, and protocol work all have explicit verification steps

## Type Consistency Check

- Repository call sites use protocol names consistently
- Recovery entrypoint is `resume_run(run_id)` throughout
- Task dedupe uses `build_task_dedupe_key(...)` consistently

Plan complete and saved to `docs/superpowers/plans/2026-05-24-run-persistence-management-implementation.md`. Two execution options:

1. Subagent-Driven (recommended) - I dispatch a fresh subagent per task, review between tasks, fast iteration
2. Inline Execution - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
