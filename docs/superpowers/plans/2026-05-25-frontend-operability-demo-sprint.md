# Frontend Operability Demo Sprint Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Improve the learning system's demo quality before the month-end deadline by making runs easier to operate, review, compare, and explain visually.

**Architecture:** Keep the existing Next.js + FastAPI structure. Prioritize frontend-first presentation upgrades where backend data already exists. Use existing run snapshots, events, tasks, cards, assessment, and learner profile history as the source of truth; backend deletion is deferred to an optional second wave.

**Tech Stack:** Next.js 15, React 19, TypeScript, CSS Modules, FastAPI, Pydantic, SQLite/in-memory repositories, unittest, Vitest.

---

## Sprint Strategy

This is a presentation sprint. The highest-value work is not adding more AI capability; it is making the existing capability visible, navigable, and defensible.

Engineering review decision: use the "display-first" scope. The main sprint excludes run deletion so the deadline work stays focused on demo impact and low-risk UI improvements.

Eng review scope decision:

- Accepted option: A, display-first sprint.
- Mainline work: historical card archive, stage switching, progress visualization, profile graph, profile before/after comparison, demo polish.
- Deferred work: run deletion and backend cascade cleanup.
- Reason: deletion touches API contracts, repository mutation behavior, SQLite cleanup, frontend optimistic UI, and extra backend tests. It is useful, but it has less demo impact than making generated learning evidence visible.

Priority order:

1. Make each run record inspectable, including all generated cards.
2. Add stage switching and progress visualization to the learning workspace.
3. Add profile visualization and before/after profile comparison.
4. Add demo polish: failure retry hints, empty states, and clearer status language.
5. Keep run deletion as a second-wave enhancement if time remains.

Recommended implementation order:

1. Run record card archive
2. Stage switcher + progress visualization
3. Profile graph + before/after comparison
4. Visual QA and demo script
5. Optional: run deletion

---

## Files And Responsibilities

- Modify `frontend/src/components/workspace/LearningWorkspace.tsx`
  Add stage switcher, progress strip, failed-card retry guidance, and selected-stage rendering.

- Modify `frontend/src/app/page.tsx`
  Track selected stage in the main workspace, pass all stage cards into workspace, and keep current-stage behavior as default.

- Modify `frontend/src/components/runs/RunDetailPage.tsx`
  Show generated cards in historical run detail, with stage tabs and compact card previews.

- Create `frontend/src/components/runs/RunCardArchive.tsx`
  Reusable historical card archive for run records.

- Modify `frontend/src/components/runs/run-detail.module.css`
  Add archive layout, card preview styles, progress indicators, and mobile behavior.

- Modify `frontend/src/components/profile/LearnerProfilePage.tsx`
  Add graphical profile overview and before/after comparison from profile history.

- Create `frontend/src/components/profile/ProfileRadarChart.tsx`
  SVG-based radar/bar hybrid visualization without adding dependencies.

- Create `frontend/src/components/profile/ProfileChangeCompare.tsx`
  Shows latest profile changes as before/after rows.

- Modify `frontend/src/components/profile/learner-profile.module.css`
  Add graph layout, comparison layout, compact metric styles, and responsive rules.

- Add or update tests:
  `frontend/src/components/runs/RunCardArchive.test.tsx`
  `frontend/src/components/workspace/LearningWorkspace.test.tsx`
  `frontend/src/components/profile/ProfileRadarChart.test.tsx`
  `frontend/src/components/profile/ProfileChangeCompare.test.tsx`

---

## Task 1: Historical Run Card Archive

**Outcome:** Every generated card from a run can be reviewed from the run detail page.

**Files:**
- Create: `frontend/src/components/runs/RunCardArchive.tsx`
- Modify: `frontend/src/components/runs/RunDetailPage.tsx`
- Modify: `frontend/src/components/runs/run-detail.module.css`
- Test: `frontend/src/components/runs/RunCardArchive.test.tsx`

- [ ] Step 1: Add a failing component test for archived cards.

Test behavior:

```tsx
import { render, screen } from "@testing-library/react";
import { RunCardArchive } from "./RunCardArchive";
import type { ResourceCard } from "@/src/lib/types";

const cards: ResourceCard[] = [
  {
    card_id: "card_1",
    run_id: "run_1",
    stage_id: "stage_1_foundation",
    card_type: "concept_explainer",
    slot_key: "concept_explainer:stage_1_foundation",
    title: "BFS 与 DFS 的核心区别",
    subtitle: "先建立清晰概念",
    status: "ready",
    priority: "primary",
    default_expanded: true,
    retryable: true,
    error: null,
    summary_tags: ["BFS", "DFS"],
    citations: [],
    source_snapshot_ids: [],
    actions: [],
    body: {
      body_type: "concept_explainer_body",
      core_explanation: {
        headline: "按层推进和沿路深入不同",
        paragraphs: ["BFS 通常按层推进。"],
      },
    },
  },
];

describe("RunCardArchive", () => {
  it("renders generated cards grouped by stage", () => {
    render(
      <RunCardArchive
        cardsByStage={{ stage_1_foundation: cards }}
        currentStage="stage_1_foundation"
        stages={[{ stage_id: "stage_1_foundation", label: "基础阶段", status: "current", goal: "理解核心概念" }]}
      />,
    );

    expect(screen.getByRole("heading", { name: "生成卡片记录" })).toBeInTheDocument();
    expect(screen.getByText("基础阶段")).toBeInTheDocument();
    expect(screen.getByText("BFS 与 DFS 的核心区别")).toBeInTheDocument();
    expect(screen.getByText("concept_explainer")).toBeInTheDocument();
  });
});
```

- [ ] Step 2: Run the test and confirm it fails because `RunCardArchive` does not exist.

Run:

```powershell
cd frontend
.\node_modules\.bin\vitest.cmd run src/components/runs/RunCardArchive.test.tsx
```

Expected: FAIL with missing module or missing component.

- [ ] Step 3: Implement `RunCardArchive`.

Implementation shape:

```tsx
"use client";

import { useState } from "react";
import type { LearningPathStage, ResourceCard } from "@/src/lib/types";
import styles from "./run-detail.module.css";

interface RunCardArchiveProps {
  cardsByStage: Record<string, ResourceCard[]>;
  currentStage: string;
  stages: LearningPathStage[];
}

function stageLabel(stageId: string, stages: LearningPathStage[]) {
  return stages.find((stage) => stage.stage_id === stageId)?.label ?? stageId;
}

function summarizeCardBody(card: ResourceCard): string {
  const body = card.body as Record<string, unknown>;
  const explanation = body.core_explanation as { headline?: string } | undefined;
  if (explanation?.headline) {
    return explanation.headline;
  }
  if (typeof body.goal === "string") {
    return body.goal;
  }
  if (typeof body.reading_hint === "string") {
    return body.reading_hint;
  }
  return card.subtitle || "这张卡片保留了本次学习任务生成的结构化内容。";
}

export function RunCardArchive({ cardsByStage, currentStage, stages }: RunCardArchiveProps) {
  const stageIds = Object.keys(cardsByStage);
  const [selectedStage, setSelectedStage] = useState(stageIds.includes(currentStage) ? currentStage : stageIds[0] ?? currentStage);
  const cards = cardsByStage[selectedStage] ?? [];

  return (
    <section className={styles.panel} aria-labelledby="card-archive-heading">
      <div className={styles.panelHeader}>
        <h2 id="card-archive-heading" className={styles.panelTitle}>生成卡片记录</h2>
        <span className={styles.cardCount}>{cards.length} 张卡片</span>
      </div>
      <div className={styles.stageTabs} role="tablist" aria-label="学习阶段">
        {stageIds.map((stageId) => (
          <button
            className={stageId === selectedStage ? styles.stageTabActive : styles.stageTab}
            key={stageId}
            onClick={() => setSelectedStage(stageId)}
            type="button"
          >
            {stageLabel(stageId, stages)}
          </button>
        ))}
      </div>
      <div className={styles.cardArchiveGrid}>
        {cards.map((card) => (
          <article className={styles.cardArchiveItem} key={card.card_id}>
            <div className={styles.cardArchiveMeta}>
              <span>{card.card_type}</span>
              <span>{card.status}</span>
            </div>
            <h3>{card.title}</h3>
            <p>{summarizeCardBody(card)}</p>
            <div className={styles.tagRow}>
              {card.summary_tags.map((tag) => <span key={tag}>{tag}</span>)}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
```

- [ ] Step 4: Render archive in `RunDetailPage`.

Add after task section:

```tsx
<RunCardArchive
  cardsByStage={run.cards_by_stage ?? {}}
  currentStage={run.current_stage}
  stages={run.learning_path?.stages ?? []}
/>
```

- [ ] Step 5: Add responsive styles.

Add styles for `panelHeader`, `cardCount`, `stageTabs`, `stageTab`, `stageTabActive`, `cardArchiveGrid`, `cardArchiveItem`, `cardArchiveMeta`, and `tagRow`.

- [ ] Step 6: Run targeted tests.

Run:

```powershell
cd frontend
.\node_modules\.bin\vitest.cmd run src/components/runs/RunCardArchive.test.tsx src/components/runs/RunDetailPage.test.tsx
```

Expected: PASS.

---

## Task 2: Stage Switching In The Main Workspace

**Outcome:** Users can switch between generated stages instead of only seeing the current stage.

**Files:**
- Modify: `frontend/src/app/page.tsx`
- Modify: `frontend/src/components/workspace/LearningWorkspace.tsx`
- Modify: `frontend/src/components/workspace/learning-workspace.module.css`
- Test: `frontend/src/components/workspace/LearningWorkspace.test.tsx`

- [ ] Step 1: Add component test for switching stage tabs.

Test behavior:

```tsx
it("switches visible cards when a stage tab is selected", async () => {
  const user = userEvent.setup();
  render(
    <LearningWorkspace
      run={runWithTwoStages}
      currentStageCards={runWithTwoStages.cards_by_stage.stage_1_foundation}
      streamState="SSE 已连接"
    />
  );

  expect(screen.getByText("第一阶段卡片")).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "练习阶段" }));
  expect(screen.getByText("第二阶段卡片")).toBeInTheDocument();
});
```

- [ ] Step 2: Extend `LearningWorkspace` to derive visible stage locally.

Implementation rule:

```tsx
const availableStages = path?.stages ?? [];
const initialStageId = run?.current_stage ?? availableStages[0]?.stage_id ?? null;
const [selectedStageId, setSelectedStageId] = useState<string | null>(initialStageId);
```

When `run?.run_id` changes, reset selected stage to `run.current_stage`.

- [ ] Step 3: Replace `currentStageCards` usage with selected-stage cards.

Implementation rule:

```tsx
const selectedStageCards = selectedStageId ? (run?.cards_by_stage?.[selectedStageId] ?? []) : currentStageCards;
```

- [ ] Step 4: Add stage tabs above the card list.

Each tab displays label, status, and ready/total card count.

- [ ] Step 5: Add fallback for stages without cards.

Empty message:

```tsx
<p className={styles.emptyStage}>这个阶段还没有生成卡片，生成完成后会自动出现在这里。</p>
```

- [ ] Step 6: Run targeted tests.

Run:

```powershell
cd frontend
.\node_modules\.bin\vitest.cmd run src/components/workspace/LearningWorkspace.test.tsx
```

Expected: PASS.

---

## Task 3: Progress Visualization

**Outcome:** The workspace clearly shows run progress, stage progress, and card readiness.

**Files:**
- Modify: `frontend/src/components/workspace/LearningWorkspace.tsx`
- Modify: `frontend/src/components/workspace/learning-workspace.module.css`
- Test: `frontend/src/components/workspace/LearningWorkspace.test.tsx`

- [ ] Step 1: Add test for progress labels.

Expected visible labels:

```tsx
expect(screen.getByText("阶段进度")).toBeInTheDocument();
expect(screen.getByText("卡片完成度")).toBeInTheDocument();
expect(screen.getByText("2/4")).toBeInTheDocument();
```

- [ ] Step 2: Compute progress values.

Implementation:

```tsx
const allStages = path?.stages ?? [];
const currentStageIndex = allStages.findIndex((stage) => stage.stage_id === run?.current_stage);
const stageProgress = allStages.length ? Math.round(((currentStageIndex + 1) / allStages.length) * 100) : 0;
const cardProgress = totalCards ? Math.round((readyCards / totalCards) * 100) : 0;
```

- [ ] Step 3: Render compact progress bars.

Add two progress rows:

```tsx
<div className={styles.progressGroup}>
  <div className={styles.progressRow}>
    <span>阶段进度</span>
    <strong>{Math.max(stageProgress, 0)}%</strong>
  </div>
  <div className={styles.progressTrack}><span style={{ width: `${Math.max(stageProgress, 0)}%` }} /></div>
  <div className={styles.progressRow}>
    <span>卡片完成度</span>
    <strong>{readyCards}/{totalCards}</strong>
  </div>
  <div className={styles.progressTrack}><span style={{ width: `${cardProgress}%` }} /></div>
</div>
```

- [ ] Step 4: Use semantic color tokens in CSS.

Use existing CSS module pattern; avoid raw component-level colors inside JSX.

- [ ] Step 5: Run tests.

Run:

```powershell
cd frontend
.\node_modules\.bin\vitest.cmd run src/components/workspace/LearningWorkspace.test.tsx
```

Expected: PASS.

---

## Task 4: Failure Retry Guidance

**Outcome:** Failed cards explain what failed and present a visible retry path.

**Files:**
- Modify: `frontend/src/components/workspace/LearningWorkspace.tsx`
- Modify: `frontend/src/components/workspace/learning-workspace.module.css`
- Test: `frontend/src/components/workspace/LearningWorkspace.test.tsx`

- [ ] Step 1: Add test for failed-card guidance.

Expected:

```tsx
expect(screen.getByText("这张卡片生成失败")).toBeInTheDocument();
expect(screen.getByRole("button", { name: /重试/ })).toBeEnabled();
```

- [ ] Step 2: Improve failed-card copy.

Use copy:

```tsx
const failedTitle = card.retryable ? "这张卡片生成失败" : "这个卡片位置暂时不可用";
```

- [ ] Step 3: Keep retry button wired to existing `regenerate_card` action.

Do not add a new backend route; reuse `POST /api/runs/{run_id}/actions/regenerate-card`.

- [ ] Step 4: Add visible pending state after retry click.

State message:

```tsx
"已请求重新生成，新的卡片会通过实时事件刷新。"
```

- [ ] Step 5: Run workspace tests.

Run:

```powershell
cd frontend
.\node_modules\.bin\vitest.cmd run src/components/workspace/LearningWorkspace.test.tsx
```

Expected: PASS.

---

## Optional Wave 2: Delete Run Records

**Status:** Deferred by engineering review. Implement only after Tasks 1-7 are complete and demo polish has passed.

**Outcome:** Run records can be deleted from history with confirmation.

**Files:**
- Create: `backend/app/application/delete_run_service.py`
- Modify: `backend/app/api/contracts.py`
- Modify: `backend/app/api/runs_controller.py`
- Modify: `backend/app/dependencies.py`
- Modify: persistence repositories as needed
- Modify: `frontend/src/lib/api.ts`
- Create: `frontend/src/components/runs/RunHistoryClient.tsx`
- Modify: `frontend/src/components/runs/RunHistoryPage.tsx`
- Modify: `frontend/src/components/runs/RunHistoryList.tsx`
- Test: `backend/tests/test_delete_run_service.py`
- Test: `backend/tests/test_delete_run_controller.py`
- Test: `frontend/src/components/runs/RunHistoryList.test.tsx`

- [ ] Optional Step 1: Add backend service tests.

Test cases:

```python
def test_delete_run_removes_run_events_tasks_and_learning_events(self):
    result = service.delete_run("run_1")
    self.assertEqual(result["status"], "deleted")
    self.assertIsNone(run_repository.get_by_run_id("run_1"))
    self.assertEqual(event_repository.list_by_run_id("run_1"), [])
    self.assertEqual(task_repository.list_by_run("run_1"), [])

def test_delete_run_returns_not_found_for_unknown_run(self):
    result = service.delete_run("missing")
    self.assertEqual(result["status"], "not_found")
```

- [ ] Optional Step 2: Implement `DeleteRunService`.

Service contract:

```python
class DeleteRunService:
    def __init__(self, *, run_repository, event_repository, task_repository, learning_event_repository=None):
        ...

    def execute(self, run_id: str) -> dict[str, object]:
        ...
```

Return shape:

```python
{"run_id": run_id, "status": "deleted"}
```

or:

```python
{"run_id": run_id, "status": "not_found"}
```

- [ ] Optional Step 3: Add repository delete methods.

Minimum required methods:

```python
delete_by_run_id(run_id: str) -> int
delete_by_run(run_id: str) -> int
```

For SQLite, use parameterized SQL only.

- [ ] Optional Step 4: Add API route.

In `runs_controller.py`:

```python
@router.delete("/{run_id}")
async def delete_run(...):
    ...
```

Return `404` when service returns `not_found`.

- [ ] Optional Step 5: Add frontend API function.

In `frontend/src/lib/api.ts`:

```ts
export async function deleteRun(runId: string): Promise<{ run_id: string; status: string }> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}`, { method: "DELETE" });
  if (!response.ok) {
    throw new Error(`Delete run failed: ${response.status}`);
  }
  return (await response.json()) as { run_id: string; status: string };
}
```

- [ ] Optional Step 6: Add history delete UI.

Use a confirmation dialog:

```ts
const confirmed = window.confirm("确定删除这条学习记录吗？删除后将无法在记录页查看。");
```

After success, remove the row from local state.

- [ ] Optional Step 7: Run tests.

Run:

```powershell
backend\.venv\Scripts\python -m unittest backend.tests.test_delete_run_service backend.tests.test_delete_run_controller
cd frontend
.\node_modules\.bin\vitest.cmd run src/components/runs/RunHistoryList.test.tsx
```

Expected: PASS.

---

## Task 5: Learner Profile Graph

**Outcome:** The learner profile page has a visual summary that can be understood at a glance.

**Files:**
- Create: `frontend/src/components/profile/ProfileRadarChart.tsx`
- Modify: `frontend/src/components/profile/LearnerProfilePage.tsx`
- Modify: `frontend/src/components/profile/learner-profile.module.css`
- Test: `frontend/src/components/profile/ProfileRadarChart.test.tsx`

- [ ] Step 1: Add test for graphical profile labels.

Expected:

```tsx
expect(screen.getByRole("img", { name: "学习者画像图形概览" })).toBeInTheDocument();
expect(screen.getByText("学习目标")).toBeInTheDocument();
expect(screen.getByText("薄弱主题")).toBeInTheDocument();
```

- [ ] Step 2: Implement dependency-free SVG visualization.

Use dimensions:

```ts
const PROFILE_AXES = [
  { key: "learning_goal", label: "学习目标" },
  { key: "knowledge_foundation", label: "知识基础" },
  { key: "weak_topics", label: "薄弱主题" },
  { key: "cognitive_style", label: "认知风格" },
  { key: "resource_preference", label: "资源偏好" },
  { key: "time_budget", label: "时间预算" },
];
```

Scoring rule:

```ts
function scoreDimension(value: unknown): number {
  if (!value || typeof value !== "object" || !("value" in value)) return 20;
  const raw = (value as { value?: unknown }).value;
  if (Array.isArray(raw)) return Math.min(100, 35 + raw.length * 18);
  if (typeof raw === "string" && raw.trim()) return 75;
  return 30;
}
```

- [ ] Step 3: Render chart and legend.

The chart should show:

- six axes
- filled polygon
- dimension labels
- compact score list beside or below the chart

- [ ] Step 4: Place it near the top of `LearnerProfilePage`.

Render after `dossierStats`, before dimension cards.

- [ ] Step 5: Run tests.

Run:

```powershell
cd frontend
.\node_modules\.bin\vitest.cmd run src/components/profile/ProfileRadarChart.test.tsx src/components/profile/LearnerProfilePage.test.tsx
```

Expected: PASS.

---

## Task 6: Profile Before/After Comparison

**Outcome:** The profile page can show how a learner changed after followup, practice, or feedback.

**Files:**
- Create: `frontend/src/components/profile/ProfileChangeCompare.tsx`
- Modify: `frontend/src/components/profile/LearnerProfilePage.tsx`
- Modify: `frontend/src/components/profile/learner-profile.module.css`
- Test: `frontend/src/components/profile/ProfileChangeCompare.test.tsx`

- [ ] Step 1: Add test for latest before/after changes.

Expected:

```tsx
expect(screen.getByText("画像变化对照")).toBeInTheDocument();
expect(screen.getByText("weak_topics")).toBeInTheDocument();
expect(screen.getByText("tree")).toBeInTheDocument();
expect(screen.getByText("graph")).toBeInTheDocument();
```

- [ ] Step 2: Implement comparison component.

Data source:

```ts
const latestEntry = history.at(-1);
const changes = latestEntry?.changes ?? [];
```

Render each change with:

- field
- previous value
- next value
- source
- updated time

- [ ] Step 3: Add empty state.

Text:

```tsx
"还没有形成前后变化。提交练习、反馈或追问后，这里会显示画像调整证据。"
```

- [ ] Step 4: Place comparison above full history list.

This makes the latest change obvious before the user reads detailed history.

- [ ] Step 5: Run tests.

Run:

```powershell
cd frontend
.\node_modules\.bin\vitest.cmd run src/components/profile/ProfileChangeCompare.test.tsx src/components/profile/LearnerProfilePage.test.tsx
```

Expected: PASS.

---

## Task 7: Demo Polish Pass

**Outcome:** The system reads as a coherent demo instead of a collection of technical pages.

**Files:**
- Modify relevant CSS modules:
  `frontend/src/app/page.module.css`
  `frontend/src/components/workspace/learning-workspace.module.css`
  `frontend/src/components/runs/run-history.module.css`
  `frontend/src/components/runs/run-detail.module.css`
  `frontend/src/components/profile/learner-profile.module.css`

- [ ] Step 1: Normalize visible status language.

Use a small formatter instead of raw backend status where prominent:

```ts
const STATUS_LABELS: Record<string, string> = {
  pending: "等待生成",
  queued: "排队中",
  streaming: "生成中",
  completed: "已完成",
  partial_completed: "部分完成",
  failed: "生成失败",
  cancelling: "取消中",
  cancelled: "已取消",
};
```

- [ ] Step 2: Make high-value demo links visible.

On main workspace, keep links to:

- run history
- current run detail
- learner profile

- [ ] Step 3: Improve empty states.

Empty states should explain what data will appear, not implementation details.

- [ ] Step 4: Check responsive behavior.

Manual check:

```powershell
cd frontend
npm run dev -- -p 3000 -H 127.0.0.1
```

Inspect:

- `http://127.0.0.1:3000`
- `http://127.0.0.1:3000/runs`
- `http://127.0.0.1:3000/runs/{runId}`
- `http://127.0.0.1:3000/runs/{runId}/profile`

- [ ] Step 5: Run build.

Run:

```powershell
cd frontend
npm run build
```

Expected: PASS.

---

## Task 8: End-To-End Demo Script

**Outcome:** The final presentation has a reliable story.

**Files:**
- Create: `docs/demo-sprint-script.md`

- [ ] Step 1: Write a five-minute demo path.

Demo path:

1. Start from workspace and create a run.
2. Watch progress visualization update.
3. Switch between stages and inspect generated cards.
4. Open run detail and show historical card archive.
5. Open learner profile and show graph + before/after changes.
6. Submit feedback or practice answer and show assessment update.
7. Return to run history and show that the same run remains inspectable.

- [ ] Step 2: Add fallback plan for unstable LLM.

Fallback:

```md
If live LLM generation is slow or unstable, use existing persisted demo runs in SQLite and explain that deterministic fallback keeps the product demonstrable while LLM calls are optional.
```

- [ ] Step 3: Add screenshots checklist.

Required screenshots:

- workspace with progress
- stage switcher
- run detail card archive
- profile graph
- before/after profile comparison
- run history linking into detail records

---

## Verification Checklist

- [ ] Frontend component tests for archive, stage switching, profile graph, and comparison pass.
- [ ] `npm run build` passes.
- [ ] Historical run detail shows all generated cards.
- [ ] Main workspace can switch stages without breaking SSE updates.
- [ ] Failed cards show clear retry guidance.
- [ ] Profile page shows graphical overview and latest before/after change.
- [ ] Mobile layout has no horizontal overflow.

---

## Risk Notes

- Frontend tests previously failed in this environment because Vitest/esbuild could not resolve config under sandbox constraints. Treat frontend test execution as a setup item early in the sprint.
- Run deletion is intentionally deferred. If it is pulled back into scope, it must remove related events and tasks or history pages may show broken references.
- Profile visualization should be explained as an evidence-density visualization, not a scientifically precise psychometric radar score.
- Avoid adding chart libraries unless time remains after core functionality; an SVG component is enough for the demo.

---

## Recommended Two-Day Sprint Schedule

Day 1:

- Implement run detail card archive.
- Implement stage switcher and progress visualization.
- Implement learner profile graph.
- Verify core frontend routes and build.

Day 2:

- Implement before/after comparison.
- Polish empty, failed, and loading states.
- Write demo script and capture screenshots.

If time is only one day:

1. Run detail card archive
2. Profile graph
3. Progress visualization
4. Profile before/after comparison

These four give the strongest visible improvement for the least risk.
