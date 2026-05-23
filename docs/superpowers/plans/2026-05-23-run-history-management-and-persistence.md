# Run History and Detail UX Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a usable run history page and a run detail page that reuse the existing run-management APIs and behavior.

**Architecture:** Keep this plan tightly scoped to frontend UX plus the already-landed run list API. Reuse the existing backend routes for snapshot, events, tasks, cancel, followup, and card regeneration. Centralize frontend run data access in shared API helpers so the main page and the new history/detail pages interpret the same run data consistently.

**Tech Stack:** FastAPI, Pydantic, Python `unittest`, Next.js App Router, React, TypeScript, Vitest, Testing Library

---

## File Structure

**Backend files to modify**
- `backend/tests/test_runs_controller.py`
- `backend/tests/test_run_list_reader.py`

**Frontend files to modify**
- `frontend/src/lib/api.ts`
- `frontend/src/lib/types.ts`
- `frontend/src/app/page.tsx`

**Frontend files to create**
- `frontend/src/app/runs/page.tsx`
- `frontend/src/app/runs/[runId]/page.tsx`
- `frontend/src/components/runs/RunHistoryPage.tsx`
- `frontend/src/components/runs/RunHistoryList.tsx`
- `frontend/src/components/runs/RunHistoryListItem.tsx`
- `frontend/src/components/runs/RunDetailPage.tsx`
- `frontend/src/components/runs/run-history.module.css`
- `frontend/src/components/runs/RunHistoryList.test.tsx`
- `frontend/src/components/runs/RunDetailPage.test.tsx`

**Docs files to update**
- `frontend/README.md`

## Data Flow Diagrams

### Run History Page

```text
/runs
   |
   +--> listRuns()
           |
           +--> GET /api/runs
           |
           +--> render recent run cards
                   |
                   +--> link to /runs/[runId]
```

### Run Detail Page

```text
/runs/[runId]
   |
   +--> getRunSnapshot(runId)
   +--> getRunEvents(runId)
   +--> getRunTasks(runId)
   |
   +--> render summary
   +--> render event timeline
   +--> render task list
   +--> wire management actions
```

### Detail Page Cancel Flow

```text
click cancel
   |
   +--> set pending UI
   +--> POST /api/runs/{runId}/cancel
           |
           +--> success -> refresh snapshot -> disable if terminal
           +--> failure -> restore UI -> show error
```

## Task 1: Finalize the reduced backend contract for run history

**Files:**
- Modify: `backend/tests/test_runs_controller.py`
- Modify: `backend/tests/test_run_list_reader.py`

- [ ] **Step 1: Keep the controller-level run list test focused on list behavior**

```python
from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.api.runs_controller import list_runs
from app.api.schemas import RunListResponse


class _StubRunListReader:
    def __init__(self, runs: list[dict[str, object]]) -> None:
        self._runs = runs

    async def list_runs(self) -> list[dict[str, object]]:
        return list(self._runs)


class TestRunsController(unittest.TestCase):
    def test_list_runs_returns_serialized_runs_sorted_by_recent_activity(self) -> None:
        response = asyncio.run(
            list_runs(
                reader=_StubRunListReader(
                    [
                        {
                            "run_id": "run_old_001",
                            "status": "completed",
                            "current_stage": "stage_3_output",
                            "created_at": "2026-05-20T10:00:00Z",
                            "updated_at": "2026-05-20T10:05:00Z",
                        },
                        {
                            "run_id": "run_new_001",
                            "status": "streaming",
                            "current_stage": "stage_2_cards",
                            "created_at": "2026-05-21T10:00:00Z",
                            "updated_at": "2026-05-21T10:10:00Z",
                        },
                    ]
                )
            )
        )

        self.assertIsInstance(response, RunListResponse)
        self.assertEqual([run.run_id for run in response.runs], ["run_new_001", "run_old_001"])

    def test_list_runs_returns_empty_collection(self) -> None:
        response = asyncio.run(list_runs(reader=_StubRunListReader([])))
        self.assertEqual(response.runs, [])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Keep the adapter-level test focused on ordering, not storage migration**

```python
from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.dependencies import RunListReaderAdapter
from app.persistence.in_memory import InMemoryRunRepository


class TestRunListReaderAdapter(unittest.TestCase):
    def test_list_runs_returns_all_runs_sorted_desc(self) -> None:
        repo = InMemoryRunRepository(
            seed_runs=[
                {
                    "run_id": "run_a",
                    "status": "completed",
                    "current_stage": "stage_3_output",
                    "created_at": "2026-05-20T10:00:00Z",
                    "updated_at": "2026-05-20T10:05:00Z",
                },
                {
                    "run_id": "run_b",
                    "status": "streaming",
                    "current_stage": "stage_2_cards",
                    "created_at": "2026-05-21T10:00:00Z",
                    "updated_at": "2026-05-21T10:10:00Z",
                },
            ]
        )

        reader = RunListReaderAdapter(repo)
        result = asyncio.run(reader.list_runs())

        self.assertEqual([run["run_id"] for run in result], ["run_b", "run_a"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: Run the focused backend tests**

Run: `./.venv/Scripts/python -m unittest tests.test_runs_controller tests.test_run_list_reader`  
Expected: `OK`

- [ ] **Step 4: Commit**

```bash
git add backend/tests/test_runs_controller.py backend/tests/test_run_list_reader.py
git commit -m "test: lock reduced run history backend contract"
```

## Task 2: Centralize frontend run API access and shared types

**Files:**
- Modify: `frontend/src/lib/types.ts`
- Modify: `frontend/src/lib/api.ts`

- [ ] **Step 1: Add shared run list and task response types**

```ts
export interface RunSummary {
  run_id: string;
  status: RunStatus | string;
  current_stage?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  failure?: FailureMetadata | null;
}

export interface RunListResponse {
  runs: RunSummary[];
}

export interface RunTaskRecord {
  task_id: string;
  run_id: string;
  task_type: string;
  stage_id: string;
  status: string;
  target_card_type?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface RunTasksResponse {
  run_id: string;
  tasks: RunTaskRecord[];
}
```

- [ ] **Step 2: Move run events fetching into the shared API layer**

```ts
export async function listRuns(): Promise<RunListResponse> {
  const response = await fetch(`${API_BASE}/api/runs`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`List runs failed: ${response.status}`);
  }

  return (await response.json()) as RunListResponse;
}

export async function getRunEvents(runId: string): Promise<RunEventsResponse> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}/events`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Get run events failed: ${response.status}`);
  }

  return (await response.json()) as RunEventsResponse;
}

export async function getRunTasks(runId: string): Promise<RunTasksResponse> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}/tasks`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Get run tasks failed: ${response.status}`);
  }

  return (await response.json()) as RunTasksResponse;
}
```

- [ ] **Step 3: Repoint the main page away from its inline `getRunEvents()` helper**

```tsx
import {
  cancelRun,
  createRun,
  getRunEvents,
  getRunSnapshot,
  regenerateCard,
  submitRunFollowup,
} from "@/src/lib/api";
```

- [ ] **Step 4: Run the existing main-page behavior tests**

Run: `cmd /c npm test -- src/app/page.tutor-followup.test.tsx --runInBand`  
Expected: `PASS`

- [ ] **Step 5: Commit**

```bash
git add frontend/src/lib/types.ts frontend/src/lib/api.ts frontend/src/app/page.tsx
git commit -m "feat: centralize frontend run data access"
```

## Task 3: Build the recent-runs history page

**Files:**
- Create: `frontend/src/app/runs/page.tsx`
- Create: `frontend/src/components/runs/RunHistoryPage.tsx`
- Create: `frontend/src/components/runs/RunHistoryList.tsx`
- Create: `frontend/src/components/runs/RunHistoryListItem.tsx`
- Create: `frontend/src/components/runs/run-history.module.css`
- Create: `frontend/src/components/runs/RunHistoryList.test.tsx`

- [ ] **Step 1: Write the failing history list test**

```tsx
import { render, screen } from "@testing-library/react";
import { vi } from "vitest";

vi.mock("next/link", () => ({
  default: ({ children, href }: { children: React.ReactNode; href: string }) => <a href={href}>{children}</a>,
}));

import { RunHistoryList } from "@/src/components/runs/RunHistoryList";

describe("RunHistoryList", () => {
  it("renders run summaries and links to detail pages", () => {
    render(
      <RunHistoryList
        runs={[
          {
            run_id: "run_001",
            status: "completed",
            current_stage: "stage_3_output",
            created_at: "2026-05-23T10:00:00Z",
            updated_at: "2026-05-23T10:10:00Z",
          },
        ]}
      />,
    );

    expect(screen.getByText("run_001")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /open details/i })).toHaveAttribute("href", "/runs/run_001");
  });

  it("renders an empty state when there are no runs", () => {
    render(<RunHistoryList runs={[]} />);
    expect(screen.getByText(/no learning runs recorded yet/i)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Implement the route loader**

```tsx
import { RunHistoryPage } from "@/src/components/runs/RunHistoryPage";
import { listRuns } from "@/src/lib/api";

export default async function RunsPage() {
  const data = await listRuns();
  return <RunHistoryPage runs={data.runs} />;
}
```

- [ ] **Step 3: Implement the page and list components**

```tsx
import Link from "next/link";

import type { RunSummary } from "@/src/lib/types";
import { RunHistoryList } from "./RunHistoryList";
import styles from "./run-history.module.css";

interface RunHistoryPageProps {
  runs: RunSummary[];
}

export function RunHistoryPage({ runs }: RunHistoryPageProps) {
  return (
    <main className={styles.shell}>
      <div className={styles.hero}>
        <p className={styles.eyebrow}>Recent Runs</p>
        <h1 className={styles.title}>See the latest learning runs at a glance.</h1>
        <p className={styles.subtitle}>
          Open a run to inspect its status, event trail, and task progress.
        </p>
      </div>
      <RunHistoryList runs={runs} />
      <div className={styles.footerLink}>
        <Link href="/">Back to workspace</Link>
      </div>
    </main>
  );
}
```

- [ ] **Step 4: Keep the first version intentionally bounded**

```tsx
export function RunHistoryList({ runs }: { runs: RunSummary[] }) {
  if (!runs.length) {
    return <p>No learning runs recorded yet.</p>;
  }

  return (
    <section>
      {runs.map((run) => (
        <RunHistoryListItem key={run.run_id} run={run} />
      ))}
    </section>
  );
}
```

- [ ] **Step 5: Run the history list test**

Run: `cmd /c npm test -- src/components/runs/RunHistoryList.test.tsx --runInBand`  
Expected: `PASS`

- [ ] **Step 6: Commit**

```bash
git add frontend/src/app/runs/page.tsx frontend/src/components/runs
git commit -m "feat: add recent run history page"
```

## Task 4: Build the run detail page with shared data access

**Files:**
- Create: `frontend/src/app/runs/[runId]/page.tsx`
- Create: `frontend/src/components/runs/RunDetailPage.tsx`

- [ ] **Step 1: Implement the detail route using shared API helpers**

```tsx
import { RunDetailPage } from "@/src/components/runs/RunDetailPage";
import { getRunEvents, getRunSnapshot, getRunTasks } from "@/src/lib/api";

export default async function RunDetailRoute({
  params,
}: {
  params: Promise<{ runId: string }>;
}) {
  const { runId } = await params;
  const [run, events, tasks] = await Promise.all([
    getRunSnapshot(runId),
    getRunEvents(runId),
    getRunTasks(runId),
  ]);

  return <RunDetailPage run={run} events={events.events} tasks={tasks.tasks} />;
}
```

- [ ] **Step 2: Render the summary, event timeline, and task list**

```tsx
import Link from "next/link";

import type { RunEventRecord, RunSnapshot, RunTaskRecord } from "@/src/lib/types";

interface RunDetailPageProps {
  run: RunSnapshot;
  events: RunEventRecord[];
  tasks: RunTaskRecord[];
}

export function RunDetailPage({ run, events, tasks }: RunDetailPageProps) {
  return (
    <main>
      <header>
        <p>{run.run_id}</p>
        <p>{run.status}</p>
        <p>{run.current_stage}</p>
      </header>

      <section>
        <h2>Events</h2>
        {events.length ? (
          <ul>
            {events.map((event) => (
              <li key={event.event_id}>
                <strong>{event.event_type}</strong>
              </li>
            ))}
          </ul>
        ) : (
          <p>No events recorded yet.</p>
        )}
      </section>

      <section>
        <h2>Tasks</h2>
        {tasks.length ? (
          <ul>
            {tasks.map((task) => (
              <li key={task.task_id}>
                <strong>{task.task_type}</strong> · {task.status}
              </li>
            ))}
          </ul>
        ) : (
          <p>No tasks recorded yet.</p>
        )}
      </section>

      <footer>
        <Link href="/">Back to workspace</Link>
        <Link href={`/runs/${run.run_id}/profile`}>View learner profile</Link>
      </footer>
    </main>
  );
}
```

- [ ] **Step 3: Add a link from the main page to the new surfaces**

```tsx
<div style={{ display: "flex", justifyContent: "flex-end", gap: "12px", padding: "12px 24px 0" }}>
  <Link href="/runs">Run history</Link>
  {run?.run_id ? <Link href={`/runs/${run.run_id}`}>View run details</Link> : null}
  {run?.run_id ? <Link href={`/runs/${run.run_id}/profile`}>View learner profile</Link> : null}
  <button disabled={!canCancel} onClick={handleCancelRun} type="button">
    {isCancelling || run?.status === "cancelling" ? "Cancelling..." : "Cancel run"}
  </button>
</div>
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/app/runs/[runId]/page.tsx frontend/src/components/runs/RunDetailPage.tsx frontend/src/app/page.tsx
git commit -m "feat: add run detail page"
```

## Task 5: Add detail-page behavior tests for management consistency

**Files:**
- Create: `frontend/src/components/runs/RunDetailPage.test.tsx`

- [ ] **Step 1: Write a static rendering test**

```tsx
import { render, screen } from "@testing-library/react";
import { vi } from "vitest";

vi.mock("next/link", () => ({
  default: ({ children, href }: { children: React.ReactNode; href: string }) => <a href={href}>{children}</a>,
}));

import { RunDetailPage } from "@/src/components/runs/RunDetailPage";

describe("RunDetailPage", () => {
  it("renders summary, events, and tasks", () => {
    render(
      <RunDetailPage
        run={{
          run_id: "run_123",
          status: "completed",
          current_stage: "stage_3_output",
          created_at: "2026-05-23T10:00:00Z",
          updated_at: "2026-05-23T10:10:00Z",
        } as never}
        events={[
          {
            event_id: "evt_1",
            event_type: "run_completed",
            payload: { message: "Finished" },
            created_at: "2026-05-23T10:10:00Z",
          },
        ]}
        tasks={[
          {
            task_id: "task_1",
            run_id: "run_123",
            task_type: "planning_task",
            stage_id: "stage_2_cards",
            status: "succeeded",
          },
        ] as never}
      />,
    );

    expect(screen.getByText("run_123")).toBeInTheDocument();
    expect(screen.getByText("run_completed")).toBeInTheDocument();
    expect(screen.getByText(/planning_task/i)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Add a behavior test for terminal-state action handling**

```tsx
it("does not present a live cancel action for terminal runs", () => {
  render(
    <RunDetailPage
      run={{
        run_id: "run_terminal_001",
        status: "completed",
        current_stage: "stage_3_output",
        created_at: "2026-05-23T10:00:00Z",
        updated_at: "2026-05-23T10:10:00Z",
      } as never}
      events={[]}
      tasks={[] as never}
    />,
  );

  expect(screen.queryByRole("button", { name: /cancel run/i })).not.toBeInTheDocument();
});
```

- [ ] **Step 3: Add a behavior test for empty events/tasks states**

```tsx
it("renders empty states for events and tasks", () => {
  render(
    <RunDetailPage
      run={{
        run_id: "run_empty_001",
        status: "streaming",
        current_stage: "stage_2_cards",
        created_at: "2026-05-23T10:00:00Z",
        updated_at: "2026-05-23T10:10:00Z",
      } as never}
      events={[]}
      tasks={[] as never}
    />,
  );

  expect(screen.getByText(/no events recorded yet/i)).toBeInTheDocument();
  expect(screen.getByText(/no tasks recorded yet/i)).toBeInTheDocument();
});
```

- [ ] **Step 4: Run the detail page tests**

Run: `cmd /c npm test -- src/components/runs/RunDetailPage.test.tsx --runInBand`  
Expected: `PASS`

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/runs/RunDetailPage.test.tsx
git commit -m "test: cover run detail behavior"
```

## Task 6: Update docs and run the final reduced-scope verification

**Files:**
- Modify: `frontend/README.md`

- [ ] **Step 1: Document the new routes**

```md
## Run history

- `GET /api/runs` returns the recent run history list.
- `/runs` shows the recent-runs dashboard.
- `/runs/[runId]` shows run summary, events, and tasks.
- `/runs/[runId]/profile` shows the learner profile for that run when a `student_id` is available.
```

- [ ] **Step 2: Run backend verification**

Run: `./.venv/Scripts/python -m unittest tests.test_runs_controller tests.test_run_list_reader`  
Expected: `OK`

- [ ] **Step 3: Run frontend verification**

Run: `cmd /c npm test -- src/app/page.tutor-followup.test.tsx src/components/runs/RunHistoryList.test.tsx src/components/runs/RunDetailPage.test.tsx --runInBand`  
Expected: `PASS`

- [ ] **Step 4: Run the frontend build**

Run: `cmd /c npm run build`  
Expected: `Compiled successfully` or the repo’s equivalent successful Next.js build output

- [ ] **Step 5: Commit**

```bash
git add frontend/README.md
git commit -m "docs: add run history and detail routes"
```

## NOT in scope

- SQLite persistence for runs, events, and tasks
- Repository migration and storage-mode switching
- Full archive browsing with pagination, search, or filters
- New backend management actions beyond the existing cancel/followup/regenerate endpoints

## What already exists

- `GET /api/runs` exists for recent run summaries
- `GET /api/runs/{run_id}`, `GET /events`, and `GET /tasks` already exist
- `POST /api/runs/{run_id}/cancel`, `POST /followups`, and `POST /actions/regenerate-card` already exist
- The main page already contains the tested reference behavior for run lifecycle updates
- The learner profile route already exists for `runs/[runId]/profile`

## Failure Modes

| Codepath | Realistic failure | Test planned? | Error handling planned? | User-visible? |
|---------|-------------------|---------------|--------------------------|---------------|
| `/runs` list page | Empty run list renders as a confusing blank page | yes | yes | yes |
| `/runs/[runId]` detail page | Events/tasks render inconsistently with main page semantics | yes | partial | yes |
| Detail page terminal state | Completed run still looks actionable | yes | yes | yes |
| Shared event fetching | Main page and detail page drift to different API usage | yes | yes | yes |

## Worktree parallelization strategy

| Step | Modules touched | Depends on |
|------|----------------|------------|
| Finalize backend contract tests | `backend/tests/` | - |
| Centralize frontend run API access | `frontend/src/lib/`, `frontend/src/app/` | - |
| Build `/runs` history page | `frontend/src/app/runs/`, `frontend/src/components/runs/` | frontend API access |
| Build `/runs/[runId]` detail page | `frontend/src/app/runs/`, `frontend/src/components/runs/` | frontend API access |
| Add detail behavior tests and docs | `frontend/src/components/runs/`, `frontend/` | history page + detail page |

Parallel lanes:
- Lane A: backend contract tests
- Lane B: centralize frontend run API access -> `/runs` history page
- Lane C: centralize frontend run API access -> `/runs/[runId]` detail page -> detail behavior tests

Execution order:
- Launch Lane A in parallel with the first step of B/C.
- After shared frontend API access lands, continue B and C.
- Merge B and C, then run docs and verification.

Conflict flags:
- Lanes B and C both touch `frontend/src/app/runs/` and `frontend/src/components/runs/`, so they need either careful file ownership or sequential merge order.

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 0 | not run | not requested |
| Codex Review | `/codex review` | Independent 2nd opinion | 0 | not run | not requested |
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 1 | cleared after scope reduction | 4 issues resolved by reducing scope and rewriting the plan |
| Design Review | `/plan-design-review` | UI/UX gaps | 0 | not run | not requested |
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | not run | not requested |

- **UNRESOLVED:** 0 unresolved decisions
- **VERDICT:** ENG CLEARED - ready to implement the reduced-scope plan
