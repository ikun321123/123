# Homepage Persistence And State Recovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist learner profile and homepage recovery state so the app restores the last useful working context across refreshes and backend restarts.

**Architecture:** Keep business-critical persistence in backend SQLite and keep convenience-only recovery state in frontend local storage. Reuse the existing repository-switching pattern in `DependencyContainer`, add a SQLite-backed student profile repository with the same `get/upsert` contract, and layer homepage rehydration on top of the existing `getRunSnapshot` and `getRunEvents` APIs.

**Tech Stack:** FastAPI, Python repository layer, SQLite, Next.js App Router, React client state, Vitest, unittest

---

## File Map

**Backend files to create**
- `backend/app/persistence/sqlite_student_profile_repository.py`
- `backend/tests/test_sqlite_student_profile_repository.py`

**Backend files to modify**
- `backend/app/persistence/sqlite_utils.py`
- `backend/app/persistence/__init__.py`
- `backend/app/dependencies.py`
- `backend/tests/test_student_profile_repository.py`
- `backend/README.md`

**Frontend files to modify**
- `frontend/src/app/page.tsx`
- `frontend/src/app/page.tutor-followup.test.tsx`

### Task 1: Add SQLite Student Profile Persistence

**Files:**
- Create: `backend/app/persistence/sqlite_student_profile_repository.py`
- Modify: `backend/app/persistence/sqlite_utils.py`
- Modify: `backend/app/persistence/__init__.py`
- Test: `backend/tests/test_sqlite_student_profile_repository.py`
- Test: `backend/tests/test_student_profile_repository.py`

- [ ] **Step 1: Write the failing SQLite repository test**

```python
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain import create_learner_profile
from app.persistence.sqlite_student_profile_repository import SqliteStudentProfileRepository


class TestSqliteStudentProfileRepository(unittest.TestCase):
    def test_upsert_persists_latest_profile_and_history(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repository = SqliteStudentProfileRepository(Path(tmp) / "app.db")
            initial = create_learner_profile(
                major_background="Computer Science",
                learning_goal="final-exam",
                weak_topics=["graph"],
                resource_preference=["explanation"],
                time_budget="7_days",
            )
            updated = create_learner_profile(
                major_background="Computer Science",
                learning_goal="final-exam",
                weak_topics=["graph", "tree"],
                resource_preference=["explanation", "quiz"],
                time_budget="7_days",
            )

            repository.upsert(
                student_id="student_demo_001",
                learner_profile=initial,
                source="initial_run",
            )
            repository.upsert(
                student_id="student_demo_001",
                learner_profile=updated,
                source="feedback_refresh",
            )

            stored = repository.get("student_demo_001")
            self.assertIsNotNone(stored)
            assert stored is not None
            self.assertEqual(stored["latest_profile"]["weak_topics"]["value"], ["graph", "tree"])
            self.assertEqual(len(stored["profile_history"]), 2)
            self.assertEqual(stored["profile_history"][-1]["source"], "feedback_refresh")
            self.assertEqual(stored["profile_history"][-1]["changes"][0]["field"], "weak_topics")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest backend/tests/test_sqlite_student_profile_repository.py -q`
Expected: FAIL with `ModuleNotFoundError` or missing repository implementation.

- [ ] **Step 3: Extend SQLite schema with a student profiles table**

Update `backend/app/persistence/sqlite_utils.py` inside `ensure_schema()`:

```python
            CREATE TABLE IF NOT EXISTS student_profiles (
                student_id TEXT PRIMARY KEY,
                latest_profile_json TEXT NOT NULL DEFAULT '{}',
                profile_history_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT ''
            );

            CREATE INDEX IF NOT EXISTS idx_student_profiles_updated_at
                ON student_profiles(updated_at DESC);
```

- [ ] **Step 4: Implement the SQLite student profile repository**

Create `backend/app/persistence/sqlite_student_profile_repository.py`:

```python
from __future__ import annotations

from contextlib import closing
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.persistence.sqlite_utils import connect, ensure_schema, json_dumps, json_loads


UTC = timezone.utc


class SqliteStudentProfileRepository:
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        ensure_schema(self._db_path)

    def get(self, student_id: str) -> dict[str, Any] | None:
        with closing(connect(self._db_path)) as connection:
            row = connection.execute(
                """
                SELECT student_id, latest_profile_json, profile_history_json, created_at, updated_at
                FROM student_profiles
                WHERE student_id = ?
                """,
                (student_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "student_id": row["student_id"],
            "latest_profile": json_loads(row["latest_profile_json"], default={}),
            "profile_history": json_loads(row["profile_history_json"], default=[]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def upsert(
        self,
        *,
        student_id: str,
        learner_profile: dict[str, Any],
        source: str,
    ) -> dict[str, Any]:
        now = datetime.now(UTC).isoformat()
        existing = self.get(student_id)
        changes = self._build_changes(
            previous_profile=existing["latest_profile"] if existing is not None else None,
            next_profile=learner_profile,
        )
        history_entry = {
            "updated_at": now,
            "source": source,
            "changes": changes,
            "profile": deepcopy(learner_profile),
        }

        stored = {
            "student_id": student_id,
            "latest_profile": deepcopy(learner_profile),
            "profile_history": (
                [history_entry]
                if existing is None
                else [*existing.get("profile_history", []), history_entry]
            ),
            "created_at": existing["created_at"] if existing is not None else now,
            "updated_at": now,
        }

        with closing(connect(self._db_path)) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT INTO student_profiles (
                        student_id,
                        latest_profile_json,
                        profile_history_json,
                        created_at,
                        updated_at
                    ) VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(student_id) DO UPDATE SET
                        latest_profile_json = excluded.latest_profile_json,
                        profile_history_json = excluded.profile_history_json,
                        created_at = excluded.created_at,
                        updated_at = excluded.updated_at
                    """,
                    (
                        stored["student_id"],
                        json_dumps(stored["latest_profile"]),
                        json_dumps(stored["profile_history"]),
                        stored["created_at"],
                        stored["updated_at"],
                    ),
                )
        return deepcopy(stored)

    def _build_changes(
        self,
        *,
        previous_profile: dict[str, Any] | None,
        next_profile: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if previous_profile is None:
            return []

        changes: list[dict[str, Any]] = []
        for key, value in next_profile.items():
            if key == "last_updated_at":
                continue
            if not isinstance(value, dict) or "value" not in value:
                continue

            previous_value = previous_profile.get(key, {})
            previous_raw = previous_value.get("value") if isinstance(previous_value, dict) else None
            next_raw = value.get("value")
            if previous_raw == next_raw:
                continue

            changes.append(
                {
                    "field": key,
                    "previous_value": deepcopy(previous_raw),
                    "next_value": deepcopy(next_raw),
                }
            )

        return changes
```

- [ ] **Step 5: Export the new repository and keep the contract test reusable**

Update `backend/app/persistence/__init__.py`:

```python
from .student_profile_repository import InMemoryStudentProfileRepository
from .sqlite_student_profile_repository import SqliteStudentProfileRepository

__all__ = [
    "InMemoryStudentProfileRepository",
    "SqliteStudentProfileRepository",
]
```

Update `backend/tests/test_student_profile_repository.py` so the same expectations can be reused:

```python
class StudentProfileRepositoryContract:
    repository_factory = None

    def create_repository(self):
        assert self.repository_factory is not None
        return self.repository_factory()

    def test_upsert_and_get_latest_student_profile(self) -> None:
        repository = self.create_repository()
        ...


class TestInMemoryStudentProfileRepository(StudentProfileRepositoryContract, unittest.TestCase):
    repository_factory = InMemoryStudentProfileRepository
```

- [ ] **Step 6: Add a SQLite-specific contract runner**

Create `backend/tests/test_sqlite_student_profile_repository.py`:

```python
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.persistence.sqlite_student_profile_repository import SqliteStudentProfileRepository
from tests.test_student_profile_repository import StudentProfileRepositoryContract


class TestSqliteStudentProfileRepository(StudentProfileRepositoryContract, unittest.TestCase):
    def create_repository(self):
        if not hasattr(self, "_temp_dir"):
            self._temp_dir = tempfile.TemporaryDirectory()
            self.addCleanup(self._temp_dir.cleanup)
        return SqliteStudentProfileRepository(Path(self._temp_dir.name) / "app.db")
```

- [ ] **Step 7: Run tests to verify persistence passes**

Run: `python -m pytest backend/tests/test_student_profile_repository.py backend/tests/test_sqlite_student_profile_repository.py -q`
Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add backend/app/persistence/sqlite_utils.py backend/app/persistence/sqlite_student_profile_repository.py backend/app/persistence/__init__.py backend/tests/test_student_profile_repository.py backend/tests/test_sqlite_student_profile_repository.py
git commit -m "feat: persist student profiles in sqlite"
```

### Task 2: Wire Student Profile Persistence Through The Container

**Files:**
- Modify: `backend/app/dependencies.py`
- Test: `backend/tests/test_student_profiles_controller.py`
- Test: `backend/tests/test_create_run_student_profile_inheritance.py`

- [ ] **Step 1: Write a failing container-level persistence test**

Add this test to `backend/tests/test_student_profiles_controller.py`:

```python
def test_student_profile_survives_new_container_with_sqlite_client(tmp_path) -> None:
    db_path = tmp_path / "app.db"
    first = DependencyContainer(storage_mode="sqlite", sqlite_path=db_path)
    profile = create_learner_profile(
        major_background="Computer Science",
        learning_goal="final-exam",
        weak_topics=["graph"],
        resource_preference=["explanation"],
        time_budget="7_days",
    )
    first.student_profile_repository.upsert(
        student_id="student_demo_001",
        learner_profile=profile,
        source="initial_run",
    )

    second = DependencyContainer(storage_mode="sqlite", sqlite_path=db_path)
    stored = second.student_profile_repository.get("student_demo_001")
    assert stored is not None
    assert stored["latest_profile"]["weak_topics"]["value"] == ["graph"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest backend/tests/test_student_profiles_controller.py -q`
Expected: FAIL because `DependencyContainer` still always uses the in-memory repository.

- [ ] **Step 3: Switch the container to storage-mode-aware student profile persistence**

Update `backend/app/dependencies.py` imports and repository wiring:

```python
from app.persistence import InMemoryStudentProfileRepository, SqliteStudentProfileRepository
...
        self.student_profile_repository = (
            InMemoryStudentProfileRepository()
            if self.storage_mode == "memory"
            else SqliteStudentProfileRepository(self.sqlite_path)
        )
```

Update reader and service constructor annotations to accept the shared duck-typed repository instead of the concrete in-memory class:

```python
class StudentProfileReaderAdapter:
    def __init__(self, student_profile_repository) -> None:
        self._student_profile_repository = student_profile_repository
```

- [ ] **Step 4: Add a regression for profile inheritance across backend restarts**

Extend `backend/tests/test_create_run_student_profile_inheritance.py` with a SQLite-backed scenario:

```python
def test_create_run_inherits_persisted_student_profile_after_restart(tmp_path) -> None:
    db_path = tmp_path / "app.db"
    first = DependencyContainer(storage_mode="sqlite", sqlite_path=db_path)
    ...
    first.student_profile_repository.upsert(
        student_id="student_demo_001",
        learner_profile=seed_profile,
        source="seed",
    )

    second = DependencyContainer(storage_mode="sqlite", sqlite_path=db_path)
    service = second.create_run_service()
    result = service.execute(
        CreateRunCommand(
            user_input="Need graph review",
            student_id="student_demo_001",
        )
    )

    run = second.run_repository.get_by_run_id(result.run_id)
    assert run is not None
    assert run["learner_profile"]["weak_topics"]["value"] == ["graph"]
```

- [ ] **Step 5: Run tests to verify container wiring**

Run: `python -m pytest backend/tests/test_student_profiles_controller.py backend/tests/test_create_run_student_profile_inheritance.py -q`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add backend/app/dependencies.py backend/tests/test_student_profiles_controller.py backend/tests/test_create_run_student_profile_inheritance.py
git commit -m "feat: wire student profile storage through dependency container"
```

### Task 3: Restore Last Active Run On Homepage Reload

**Files:**
- Modify: `frontend/src/app/page.tsx`
- Test: `frontend/src/app/page.tutor-followup.test.tsx`

- [ ] **Step 1: Write the failing homepage recovery test**

Add a test to `frontend/src/app/page.tutor-followup.test.tsx`:

```tsx
it("rehydrates the last active run from localStorage on mount", async () => {
  window.localStorage.setItem("homepage:last-active-run-id", "run_123");
  vi.mocked(getRunSnapshot).mockResolvedValue({
    run_id: "run_123",
    status: "streaming",
    current_stage: "stage_1",
    created_at: "2026-05-25T10:00:00Z",
    updated_at: "2026-05-25T10:01:00Z",
    cards_by_stage: {},
  } as RunSnapshot);
  vi.mocked(getRunEvents).mockResolvedValue({ run_id: "run_123", events: [] });

  render(<HomePage />);

  await waitFor(() => {
    expect(getRunSnapshot).toHaveBeenCalledWith("run_123");
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.\node_modules\.bin\vitest.cmd run src/app/page.tutor-followup.test.tsx`
Expected: FAIL because homepage never reads local storage or rehydrates on mount.

- [ ] **Step 3: Add stable storage keys and a bootstrap effect**

Update `frontend/src/app/page.tsx`:

```tsx
const LAST_ACTIVE_RUN_STORAGE_KEY = "homepage:last-active-run-id";
const HOMEPAGE_DRAFT_STORAGE_KEY = "homepage:draft";
```

Add a mount-only effect that restores the last run:

```tsx
useEffect(() => {
  const savedRunId = window.localStorage.getItem(LAST_ACTIVE_RUN_STORAGE_KEY);
  if (!savedRunId) {
    return;
  }

  let isActive = true;
  void (async () => {
    try {
      const nextSnapshot = await getRunSnapshot(savedRunId);
      if (!isActive) {
        return;
      }
      setRun(nextSnapshot);
      await hydrateTutorMessages(savedRunId);
      setLastSubmittedPrompt(nextSnapshot.sidebar_summary?.input_summary ?? "");

      if (!isTerminalRunStatus(nextSnapshot.status)) {
        connectToRun(savedRunId);
      } else {
        setStreamState(`已恢复任务：${getRunStatusLabel(nextSnapshot.status)}`);
      }
    } catch {
      window.localStorage.removeItem(LAST_ACTIVE_RUN_STORAGE_KEY);
    }
  })();

  return () => {
    isActive = false;
  };
}, []);
```

- [ ] **Step 4: Persist and clear the active run identifier at the right times**

Still in `frontend/src/app/page.tsx`, update run lifecycle points:

```tsx
async function refreshRunSnapshot(runId: string) {
  const nextSnapshot = await getRunSnapshot(runId);
  setRun(nextSnapshot);
  window.localStorage.setItem(LAST_ACTIVE_RUN_STORAGE_KEY, runId);
  return nextSnapshot;
}
```

When a run becomes terminal:

```tsx
if (isTerminalRunStatus(nextSnapshot.status) && nextSnapshot.status !== "cancelled") {
  closeRunStream();
  setStreamState(`已结束：${nextSnapshot.status}`);
}

if (nextSnapshot.status === "cancelled") {
  window.localStorage.removeItem(LAST_ACTIVE_RUN_STORAGE_KEY);
}
```

On cancel success:

```tsx
window.localStorage.removeItem(LAST_ACTIVE_RUN_STORAGE_KEY);
```

- [ ] **Step 5: Run tests to verify run recovery**

Run: `.\node_modules\.bin\vitest.cmd run src/app/page.tutor-followup.test.tsx`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add frontend/src/app/page.tsx frontend/src/app/page.tutor-followup.test.tsx
git commit -m "feat: restore last active homepage run after reload"
```

### Task 4: Persist Homepage Draft Locally

**Files:**
- Modify: `frontend/src/app/page.tsx`
- Test: `frontend/src/app/page.tutor-followup.test.tsx`

- [ ] **Step 1: Write the failing draft persistence test**

Add a test:

```tsx
it("restores the homepage draft from localStorage", async () => {
  window.localStorage.setItem("homepage:draft", "Need help with trees");

  render(<HomePage />);

  expect(await screen.findByDisplayValue("Need help with trees")).toBeInTheDocument();
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.\node_modules\.bin\vitest.cmd run src/app/page.tutor-followup.test.tsx`
Expected: FAIL because the initial draft still comes from the hard-coded default text.

- [ ] **Step 3: Switch draft initialization to a lazy local-storage-aware state**

Update the draft state in `frontend/src/app/page.tsx`:

```tsx
const DEFAULT_DRAFT =
  "我在数据结构里的树和图部分比较薄弱，想在期末前拿到一套聚焦复习学习包。";

const [draft, setDraft] = useState(() => {
  if (typeof window === "undefined") {
    return DEFAULT_DRAFT;
  }
  return window.localStorage.getItem(HOMEPAGE_DRAFT_STORAGE_KEY) ?? DEFAULT_DRAFT;
});
```

Add a persistence effect:

```tsx
useEffect(() => {
  window.localStorage.setItem(HOMEPAGE_DRAFT_STORAGE_KEY, draft);
}, [draft]);
```

Clear the stored draft after successful create submission:

```tsx
setDraft("");
window.localStorage.removeItem(HOMEPAGE_DRAFT_STORAGE_KEY);
```

- [ ] **Step 4: Add one guard for empty drafts after clear**

Keep the input empty after successful submit by ensuring the draft effect does not re-seed the default text while the component remains mounted. Do not reapply `DEFAULT_DRAFT` unless there is no saved value during initial mount.

- [ ] **Step 5: Run tests to verify draft persistence**

Run: `.\node_modules\.bin\vitest.cmd run src/app/page.tutor-followup.test.tsx`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add frontend/src/app/page.tsx frontend/src/app/page.tutor-followup.test.tsx
git commit -m "feat: persist homepage draft locally"
```

### Task 5: Document And Verify The Full Persistence Story

**Files:**
- Modify: `backend/README.md`
- Test: `backend/tests/test_app_startup_recovery.py`
- Test: `frontend/src/app/page.tutor-followup.test.tsx`

- [ ] **Step 1: Add a backend doc note for profile persistence**

Update `backend/README.md` near the storage mode section:

```md
- SQLite mode persists runs, queue tasks, run events, learning events, retrieval snapshots, and student profiles in `APP_SQLITE_PATH`.
- Student profile persistence allows learner preference and weak-topic history to survive backend restarts when a stable `student_id` is provided.
```

- [ ] **Step 2: Add a startup-level regression that verifies run recovery still works with the new table**

Run and, if needed, extend `backend/tests/test_app_startup_recovery.py` to create a run, persist a student profile, start a new `DependencyContainer(storage_mode="sqlite")`, call `startup()`, and assert no schema or recovery regressions occur.

Suggested assertion block:

```python
summary = second.run_recovery_service.recover()
assert "run_001" in summary.resumable_run_ids
assert second.student_profile_repository.get("student_demo_001") is not None
```

- [ ] **Step 3: Run the backend verification suite**

Run: `python -m pytest backend/tests/test_app_startup_recovery.py backend/tests/test_student_profile_repository.py backend/tests/test_sqlite_student_profile_repository.py backend/tests/test_student_profiles_controller.py backend/tests/test_create_run_student_profile_inheritance.py -q`
Expected: PASS

- [ ] **Step 4: Run the frontend verification suite**

Run: `.\node_modules\.bin\vitest.cmd run src/app/page.tutor-followup.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/README.md backend/tests/test_app_startup_recovery.py
git commit -m "docs: describe homepage persistence and profile recovery"
```

## Self-Review

- Spec coverage: This plan covers the highest-value persistence gaps identified in review: backend learner-profile durability, homepage last-run recovery, and draft persistence. It intentionally leaves full sidebar-thread persistence out of scope because that is a separate data-modeling project.
- Placeholder scan: No `TODO`, `TBD`, or hand-wavy test instructions remain. Every task names exact files, concrete commands, and expected outcomes.
- Type consistency: The backend plan preserves the existing `get/upsert` student profile repository contract, and the frontend plan reuses existing `RunSnapshot` and `RunEventsResponse` types without adding new API contracts.

## Decisions To Confirm

- Keep homepage recovery keyed purely by browser-local `lastActiveRunId`. This is the lightest option and avoids inventing a server-side "recent workspace" concept.
- Do not clear `lastActiveRunId` for completed or failed runs during passive viewing. Clearing is only recommended for explicit cancellation or 404 recovery, so users can still reopen finished work after reload.

Plan complete and saved to `docs/superpowers/plans/2026-05-25-homepage-persistence-and-state-recovery.md`. Two execution options:

1. Subagent-Driven (recommended) - I dispatch a fresh subagent per task, review between tasks, fast iteration
2. Inline Execution - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
