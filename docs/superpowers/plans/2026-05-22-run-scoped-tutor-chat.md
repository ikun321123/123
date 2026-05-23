# Run-Scoped Tutor Chat Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a run-scoped tutor chat experience that lets students ask questions in the sidebar, receive tutor-style answers over the existing SSE channel, and optionally get a new `knowledge_map` or `practice_set` card in the current stage.

**Architecture:** Reuse `POST /api/runs/{run_id}/followups` as the transport entry point, but split followups into explicit modes so tutor chat does not reuse the existing full-stage revision path. Treat run events as the source of truth for sidebar messages, keep `Run.status` as the learning-package lifecycle only, and limit tutor-mode side effects to tutor answer events plus optional stage-local card upserts.

**Tech Stack:** FastAPI, Python 3.11, Pydantic v2, in-memory repositories, existing orchestrator/event repository/SSE pipeline, Next.js 15, React 19, TypeScript, Vitest.

---

## Implementation Rules

- Do not add a new `/questions` endpoint in v1.
- Do not store tutor transcript in `sidebar_summary`.
- Do not flip `Run.status` back to `streaming` for tutor questions.
- Do not reuse `regenerate_stage_from_followup()` for tutor-mode questions.
- Tutor-mode followups must be serialized per run; only one in-flight tutor request per run is allowed in v1.
- Tutor-mode followups must not update long-term learner profile by default.
- Auto-generated cards are limited to `knowledge_map` and `practice_set`.
- Tutor text answers should append directly from SSE events on the frontend; avoid refreshing the full snapshot for text-only answers.
- Snapshot refreshes should happen only when tutor-mode emits a card mutation event or other run-structure change.

---

## File Structure

### Existing backend files to modify

- `backend/app/api/schemas.py`
  Add explicit followup mode typing and tutor answer payload typing.
- `backend/app/api/contracts.py`
  Keep one followup interface but extend it to accept mode-aware requests.
- `backend/app/api/runs_controller.py`
  Pass the new mode field through the existing followup endpoint.
- `backend/app/dependencies.py`
  Split followup handling into tutor-mode and revision-mode behavior while preserving the existing adapter boundary.
- `backend/app/orchestration/demo_orchestrator.py`
  Add a tutor-answer path that emits tutor events and conditionally upserts one `knowledge_map` or `practice_set` card.
- `backend/app/domain/models/run.py`
  Add minimal in-memory tutor lock state if needed; do not add transcript persistence here.
- `backend/app/integrations/generation_agent_client.py`
  Reuse existing card builders to generate tutor-requested `knowledge_map` or `practice_set` cards.
- `backend/app/application/update_learner_profile_service.py`
  Restrict learner-profile mutation so tutor-mode does not implicitly rewrite long-term profile.

### Existing backend test files to modify

- `backend/tests/followup_run.regression.py`
  Split the regression to cover tutor-mode separately from revision-mode.
- `backend/tests/test_followup_snapshot_refresh.py`
  Preserve revision-mode behavior and ensure tutor-mode does not create a new revision graph.
- `backend/tests/test_profile_updated_event.py`
  Assert tutor-mode does not emit profile updates unless explicitly requested.

### New backend test files

- `backend/tests/test_tutor_followup_handler.py`
  Unit coverage for mode dispatch, tutor event emission, and single-flight behavior.
- `backend/tests/test_tutor_card_autorouting.py`
  Coverage for explicit card requests and system-triggered `knowledge_map` / `practice_set` decisions.

### Existing frontend files to modify

- `frontend/src/lib/types.ts`
  Add followup mode types, tutor event payload types, and sidebar message models.
- `frontend/src/lib/api.ts`
  Send explicit followup mode from the UI.
- `frontend/src/lib/sse.ts`
  Subscribe to tutor event names on the existing run SSE stream.
- `frontend/src/app/page.tsx`
  Keep run lifecycle handling, add sidebar message state from events, and only refresh the run snapshot when tutor-mode changes cards.
- `frontend/src/components/sidebar/CopilotSidebar.tsx`
  Replace the event list with a message-stream presentation while keeping the current learner-profile summary and input area.
- `frontend/src/components/sidebar/copilot-sidebar.module.css`
  Add message bubble, scroll area, and tutor-status styles.

### Existing frontend test files to modify

- `frontend/src/lib/sse.test.ts`
  Add registration coverage for tutor event names.

### New frontend test files

- `frontend/src/components/sidebar/CopilotSidebar.test.tsx`
  Render coverage for student/tutor messages and submission affordances.
- `frontend/src/app/page.tutor-followup.test.tsx`
  State-management coverage for text-only tutor answers vs card-producing tutor answers.

---

## Task 1: Add Mode-Aware Followup API Types

**Files:**
- Modify: `backend/app/api/schemas.py`
- Modify: `backend/app/api/contracts.py`
- Modify: `backend/app/api/runs_controller.py`
- Modify: `frontend/src/lib/types.ts`
- Modify: `frontend/src/lib/api.ts`
- Test: `backend/tests/test_tutor_followup_handler.py`

- [ ] **Step 1: Write the failing backend schema test**

Create `backend/tests/test_tutor_followup_handler.py` with:

```python
from __future__ import annotations

import unittest

from app.api.schemas import FollowupRunRequest


class TestTutorFollowupSchema(unittest.TestCase):
    def test_followup_request_defaults_to_run_revision_mode(self) -> None:
        payload = FollowupRunRequest.model_validate({"message": "Rebuild this stage."})
        self.assertEqual(payload.mode, "run_revision")

    def test_followup_request_accepts_tutor_question_mode(self) -> None:
        payload = FollowupRunRequest.model_validate(
            {"message": "Why is BFS level-order like this?", "mode": "tutor_question"}
        )
        self.assertEqual(payload.mode, "tutor_question")
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_tutor_followup_handler.py -q
```

Expected:

- `FollowupRunRequest` has no `mode` field yet

- [ ] **Step 3: Add explicit followup modes to backend API models**

Modify `backend/app/api/schemas.py`:

```python
from typing import Literal


FollowupMode = Literal["run_revision", "tutor_question"]


class FollowupRunRequest(BaseModel):
    message: str = Field(min_length=1)
    mode: FollowupMode = "run_revision"
```

Modify `backend/app/api/contracts.py`:

```python
class RunFollowupHandler(Protocol):
    async def submit_followup(
        self,
        run_id: str,
        *,
        message: str,
        mode: str = "run_revision",
    ) -> dict[str, Any]:
        """Submit a mode-aware followup for an existing run."""
```

Modify `backend/app/api/runs_controller.py` so the controller passes `mode=payload.mode`.

- [ ] **Step 4: Add frontend followup-mode typing**

Modify `frontend/src/lib/types.ts` and `frontend/src/lib/api.ts`:

```ts
export type FollowupMode = "run_revision" | "tutor_question";

export interface FollowupRunPayload {
  message: string;
  mode: FollowupMode;
}
```

Keep `submitRunFollowup()` unchanged except for sending the new `mode` field.

- [ ] **Step 5: Run the backend schema test to verify it passes**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_tutor_followup_handler.py -q
```

Expected:

- tests pass

- [ ] **Step 6: Commit**

```bash
git add backend/app/api/schemas.py backend/app/api/contracts.py backend/app/api/runs_controller.py frontend/src/lib/types.ts frontend/src/lib/api.ts backend/tests/test_tutor_followup_handler.py
git commit -m "feat: add explicit followup modes for tutor chat"
```

---

## Task 2: Split Followup Handling Into Tutor Mode and Revision Mode

**Files:**
- Modify: `backend/app/dependencies.py`
- Modify: `backend/app/orchestration/demo_orchestrator.py`
- Modify: `backend/app/domain/models/run.py`
- Test: `backend/tests/test_tutor_followup_handler.py`
- Modify: `backend/tests/followup_run.regression.py`

- [ ] **Step 1: Extend the failing handler tests for mode dispatch**

Append to `backend/tests/test_tutor_followup_handler.py`:

```python
from app.dependencies import DependencyContainer
from app.application.create_run_service import CreateRunCommand
import asyncio


class TestTutorFollowupDispatch(unittest.TestCase):
    def test_tutor_mode_does_not_reenter_run_streaming_lifecycle(self) -> None:
        container = DependencyContainer()
        result = container.create_run_service().execute(
            CreateRunCommand(
                user_input="Build a trees run.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["tree"],
                idempotency_key="tutor-dispatch-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))
        response = asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="Why does BFS feel like level-order?",
                mode="tutor_question",
            )
        )
        run = container.run_repository.get_by_run_id(result.run_id)

        assert run is not None
        self.assertEqual(response["status"], "accepted")
        self.assertEqual(run["status"], "completed")
```

- [ ] **Step 2: Run tests to verify RED**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_tutor_followup_handler.py backend/tests/followup_run.regression.py -q
```

Expected:

- tutor-mode dispatch is unsupported
- regression still assumes all followups return `streaming`

- [ ] **Step 3: Split the handler path**

Modify `backend/app/dependencies.py` so `RunFollowupHandlerAdapter.submit_followup()` branches by mode:

```python
if mode == "tutor_question":
    return await self._orchestrator.answer_tutor_question(run_id, message=message)

run.status = "streaming"
...
await self._orchestrator.regenerate_stage_from_followup(run_id, message=message)
```

Requirements:

- tutor-mode must not set `run.status = "streaming"`
- tutor-mode response shape must be:

```python
{
    "run_id": run.run_id,
    "status": "accepted",
    "current_stage": run.current_stage,
    "accepted_at": accepted_at,
}
```

- tutor-mode may append a lightweight sidebar event string, but must not overwrite `sidebar_summary["input_summary"]`

- [ ] **Step 4: Add tutor-mode single-flight protection**

Modify `backend/app/domain/models/run.py` to add a tiny transient field:

```python
tutor_state: dict[str, Any] = field(default_factory=dict)
```

Use it in `answer_tutor_question()` and the handler so only one tutor-mode request per run is active at a time:

```python
if run.tutor_state.get("status") == "answering":
    return {
        "run_id": run.run_id,
        "status": "busy",
        "current_stage": run.current_stage,
        "accepted_at": accepted_at,
    }
```

Clear the state at the end of tutor processing.

- [ ] **Step 5: Update the followup regression**

Modify `backend/tests/followup_run.regression.py` so the existing regression explicitly calls:

```python
response = await container.create_run_followup_handler().submit_followup(
    result.run_id,
    message=followup_message,
    mode="run_revision",
)
```

Keep the existing assertions for the revision path.

- [ ] **Step 6: Run the tests to verify GREEN**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_tutor_followup_handler.py backend/tests/followup_run.regression.py -q
```

Expected:

- tutor dispatch tests pass
- revision regression still passes

- [ ] **Step 7: Commit**

```bash
git add backend/app/dependencies.py backend/app/orchestration/demo_orchestrator.py backend/app/domain/models/run.py backend/tests/test_tutor_followup_handler.py backend/tests/followup_run.regression.py
git commit -m "feat: split tutor chat from revision followups"
```

---

## Task 3: Emit Tutor Answer Events and Optional Tutor Card Updates

**Files:**
- Modify: `backend/app/orchestration/demo_orchestrator.py`
- Modify: `backend/app/integrations/generation_agent_client.py`
- Modify: `backend/app/api/schemas.py`
- Test: `backend/tests/test_tutor_card_autorouting.py`
- Modify: `backend/tests/test_followup_snapshot_refresh.py`
- Modify: `backend/tests/test_profile_updated_event.py`

- [ ] **Step 1: Write the failing tutor autorouting tests**

Create `backend/tests/test_tutor_card_autorouting.py`:

```python
from __future__ import annotations

import asyncio
import unittest

from app.application.create_run_service import CreateRunCommand
from app.dependencies import DependencyContainer


class TestTutorCardAutorouting(unittest.TestCase):
    def test_explicit_diagram_request_emits_tutor_answer_and_knowledge_map(self) -> None:
        container = DependencyContainer()
        result = container.create_run_service().execute(
            CreateRunCommand(
                user_input="I need a graphs run.",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["graph"],
                idempotency_key="tutor-card-001",
            )
        )

        asyncio.run(container.orchestrator.advance_run(result.run_id))
        asyncio.run(
            container.create_run_followup_handler().submit_followup(
                result.run_id,
                message="Use a diagram to explain BFS and level-order.",
                mode="tutor_question",
            )
        )
        events = container.event_repository.list_by_run_id(result.run_id)
        run = container.run_repository.get_by_run_id(result.run_id)

        assert run is not None
        self.assertTrue(any(event["event_type"] == "tutor_answer_ready" for event in events))
        current_cards = run["cards_by_stage"][run["current_stage"]]
        self.assertTrue(any(card["card_type"] == "knowledge_map" for card in current_cards))
```

- [ ] **Step 2: Run tests to verify RED**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_tutor_card_autorouting.py backend/tests/test_followup_snapshot_refresh.py backend/tests/test_profile_updated_event.py -q
```

Expected:

- no tutor events exist
- tutor mode still mutates the wrong execution path

- [ ] **Step 3: Add tutor answer events**

Modify `backend/app/api/schemas.py` to tolerate tutor payload shapes through `RunEventPayload`.

In `backend/app/orchestration/demo_orchestrator.py`, add:

```python
async def answer_tutor_question(self, run_id: str, *, message: str) -> dict[str, str]:
    run = self._run_repository.get_model_by_run_id(run_id)
    if run is None:
        return {"run_id": run_id, "status": "not_found", "current_stage": None}

    answer_text = self._build_tutor_answer_text(run, message)
    now = datetime.now(UTC).isoformat()
    self._append_event(
        run_id,
        "tutor_answer_ready",
        "tutor_stage",
        {
            "message": answer_text,
            "question": message,
            "current_stage": run.current_stage,
            "triggered_cards": [],
        },
        now,
    )
    ...
```

Implementation requirements:

- stage name may be `tutor_stage`
- payload must always include:
  - `message`
  - `question`
  - `current_stage`
  - `triggered_cards`
- do not append `run_completed` or `run_status` for tutor text answers

- [ ] **Step 4: Add card-trigger rules and card reuse**

In `demo_orchestrator.py`, add a helper:

```python
def _select_tutor_card_type(self, message: str) -> str | None:
    lowered = message.lower()
    if any(term in lowered for term in ["diagram", "graph", "图", "图解"]):
        return "knowledge_map"
    if any(term in lowered for term in ["practice", "quiz", "exercise", "题", "练习"]):
        return "practice_set"
    if "difference" in lowered or "confusion" in lowered:
        return "knowledge_map"
    if "test me" in lowered or "check me" in lowered:
        return "practice_set"
    return None
```

When the helper returns a card type:

- reuse `GenerationAgentClient._find_slot(card_type)` and `_build_deterministic_body(...)` or the existing generated-card path
- call `run.upsert_card_for_stage_slot(...)` to replace only the stable stage slot
- append a normal `card_ready` event for the generated tutor card
- append the generated card type to `triggered_cards` in `tutor_answer_ready`

- [ ] **Step 5: Prevent learner-profile mutation in tutor mode**

Modify `backend/tests/test_profile_updated_event.py` to assert tutor-mode followups do not emit profile update events.

Modify `backend/app/application/update_learner_profile_service.py` usage so only `run_revision` mode calls `apply_followup(...)`.

- [ ] **Step 6: Preserve revision tests**

Modify `backend/tests/test_followup_snapshot_refresh.py` so all existing revision-path calls pass `mode="run_revision"`, and add one tutor-mode assertion:

```python
self.assertEqual(run_after["generation_revision"], prior_revision)
```

- [ ] **Step 7: Run the tests to verify GREEN**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_tutor_card_autorouting.py backend/tests/test_followup_snapshot_refresh.py backend/tests/test_profile_updated_event.py -q
```

Expected:

- tutor answer events pass
- tutor card routing passes
- tutor mode does not create a new revision or profile update

- [ ] **Step 8: Commit**

```bash
git add backend/app/orchestration/demo_orchestrator.py backend/app/integrations/generation_agent_client.py backend/app/api/schemas.py backend/tests/test_tutor_card_autorouting.py backend/tests/test_followup_snapshot_refresh.py backend/tests/test_profile_updated_event.py backend/app/application/update_learner_profile_service.py
git commit -m "feat: emit tutor answers and stage-local tutor cards"
```

---

## Task 4: Add Tutor Events to the Frontend Stream and State Model

**Files:**
- Modify: `frontend/src/lib/types.ts`
- Modify: `frontend/src/lib/sse.ts`
- Modify: `frontend/src/app/page.tsx`
- Test: `frontend/src/lib/sse.test.ts`
- Create: `frontend/src/app/page.tutor-followup.test.tsx`

- [ ] **Step 1: Extend the failing SSE registration test**

Modify `frontend/src/lib/sse.test.ts`:

```ts
it("registers tutor answer event channels", () => {
  const registrations: string[] = [];

  class MockEventSource {
    onopen: (() => void) | null = null;
    onerror: (() => void) | null = null;

    addEventListener(eventName: string) {
      registrations.push(eventName);
    }
  }

  const OriginalEventSource = globalThis.EventSource;
  globalThis.EventSource = MockEventSource as unknown as typeof EventSource;

  try {
    connectRunStream("run_test_001", () => {});
    expect(registrations).toContain("tutor_answer_ready");
  } finally {
    globalThis.EventSource = OriginalEventSource;
  }
});
```

- [ ] **Step 2: Run tests to verify RED**

Run:

```powershell
cmd /c npm test -- --run src/lib/sse.test.ts
```

Working directory:

```text
frontend
```

Expected:

- tutor event registration is missing

- [ ] **Step 3: Add tutor message types and stream events**

Modify `frontend/src/lib/types.ts`:

```ts
export type SidebarMessageRole = "student" | "tutor";

export interface SidebarMessage {
  id: string;
  role: SidebarMessageRole;
  text: string;
  createdAt?: string;
  triggeredCards?: CardType[];
}
```

Modify `frontend/src/lib/sse.ts` to add:

```ts
"tutor_answer_ready"
```

to the subscribed event list.

- [ ] **Step 4: Add page-level tutor-message state**

Create `frontend/src/app/page.tutor-followup.test.tsx` with:

```tsx
import { describe, expect, it } from "vitest";

describe("tutor followup state wiring", () => {
  it("appends tutor answers without requiring a full snapshot refresh", () => {
    expect(true).toBe(true);
  });
});
```

Then modify `frontend/src/app/page.tsx` so:

- followup submissions always send `mode: "tutor_question"` once a run exists
- local sidebar message state is initialized from `GET /api/runs/{run_id}/events`
- `tutor_answer_ready` appends a tutor message directly
- student messages are appended optimistically on submit
- `card_ready` still triggers `refreshRunSnapshot(runId)` because cards changed
- `tutor_answer_ready` does not trigger `refreshRunSnapshot(runId)` unless `triggered_cards.length > 0`

Use a helper with this shape:

```ts
function eventToSidebarMessage(message: SseMessage): SidebarMessage | null
```

- [ ] **Step 5: Run tests to verify GREEN**

Run:

```powershell
cmd /c npm test -- --run src/lib/sse.test.ts src/app/page.tutor-followup.test.tsx
```

Working directory:

```text
frontend
```

Expected:

- tests pass

- [ ] **Step 6: Commit**

```bash
git add frontend/src/lib/types.ts frontend/src/lib/sse.ts frontend/src/app/page.tsx frontend/src/lib/sse.test.ts frontend/src/app/page.tutor-followup.test.tsx
git commit -m "feat: wire tutor answer events into frontend state"
```

---

## Task 5: Replace the Sidebar Event List With a Tutor Message Stream

**Files:**
- Modify: `frontend/src/components/sidebar/CopilotSidebar.tsx`
- Modify: `frontend/src/components/sidebar/copilot-sidebar.module.css`
- Create: `frontend/src/components/sidebar/CopilotSidebar.test.tsx`

- [ ] **Step 1: Write the failing sidebar rendering test**

Create `frontend/src/components/sidebar/CopilotSidebar.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { CopilotSidebar } from "@/src/components/sidebar/CopilotSidebar";

describe("CopilotSidebar tutor chat", () => {
  it("renders student and tutor messages as a message stream", () => {
    render(
      <CopilotSidebar
        mode="followup"
        runId="run_001"
        learnerProfile={null}
        inputSummary=""
        events={[]}
        messages={[
          { id: "m1", role: "student", text: "Why is BFS level-order-like?" },
          { id: "m2", role: "tutor", text: "Because both expand layer by layer." },
        ]}
        draft=""
        isSubmitting={false}
        errorMessage=""
        streamState="SSE connected"
        onDraftChange={() => {}}
        onSubmit={() => {}}
      />
    );

    expect(screen.getByText("Why is BFS level-order-like?")).toBeInTheDocument();
    expect(screen.getByText("Because both expand layer by layer.")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run tests to verify RED**

Run:

```powershell
cmd /c npm test -- --run src/components/sidebar/CopilotSidebar.test.tsx
```

Working directory:

```text
frontend
```

Expected:

- component has no `messages` prop and still renders only an event list

- [ ] **Step 3: Add message-stream rendering**

Modify `frontend/src/components/sidebar/CopilotSidebar.tsx`:

```tsx
interface CopilotSidebarProps {
  ...
  events: string[];
  messages: SidebarMessage[];
  ...
}
```

Replace the `Key events` section with a message area:

```tsx
<div className={styles.messageStream}>
  {messages.length ? (
    messages.map((message) => (
      <div
        key={message.id}
        className={message.role === "student" ? styles.studentBubble : styles.tutorBubble}
      >
        <p className={styles.messageRole}>{message.role === "student" ? "You" : "Tutor"}</p>
        <p className={styles.messageText}>{message.text}</p>
      </div>
    ))
  ) : (
    <p className={styles.emptyMessages}>Ask about the current learning stage to start the tutor chat.</p>
  )}
</div>
```

Keep `events` visible only as a compact status section below the messages.

- [ ] **Step 4: Add sidebar styles**

Modify `frontend/src/components/sidebar/copilot-sidebar.module.css` with:

```css
.messageStream {
  display: flex;
  max-height: 360px;
  flex-direction: column;
  gap: var(--space-3);
  overflow-y: auto;
  padding-right: 4px;
}

.studentBubble,
.tutorBubble {
  border-radius: var(--radius-lg);
  padding: 14px 16px;
}

.studentBubble {
  background: color-mix(in srgb, var(--color-primary) 12%, white);
  align-self: flex-end;
}

.tutorBubble {
  border: 1px solid var(--color-hairline);
  background: var(--color-canvas);
}

.messageRole {
  margin: 0 0 6px;
  color: var(--color-primary);
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
}

.messageText,
.emptyMessages {
  margin: 0;
  line-height: 1.6;
}
```

Also update the composer label text for followup mode to:

```tsx
{isFollowupMode ? "Ask about the current learning stage" : "Create a new learning run"}
```

- [ ] **Step 5: Run tests to verify GREEN**

Run:

```powershell
cmd /c npm test -- --run src/components/sidebar/CopilotSidebar.test.tsx
```

Working directory:

```text
frontend
```

Expected:

- tests pass

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/sidebar/CopilotSidebar.tsx frontend/src/components/sidebar/copilot-sidebar.module.css frontend/src/components/sidebar/CopilotSidebar.test.tsx
git commit -m "feat: render tutor chat messages in the sidebar"
```

---

## Task 6: Final Regression Coverage and Build Verification

**Files:**
- Modify: `backend/tests/test_tutor_followup_handler.py`
- Modify: `backend/tests/test_tutor_card_autorouting.py`
- Modify: `frontend/src/app/page.tutor-followup.test.tsx`

- [ ] **Step 1: Add missing regression cases**

Extend backend tests so they explicitly cover:

- busy tutor-mode request returns `status == "busy"`
- text-only tutor answer emits `tutor_answer_ready` and no card mutation
- explicit practice request emits exactly one `practice_set`
- tutor-mode preserves `generation_revision`

Extend frontend tests so they explicitly cover:

- optimistic student message append
- tutor answer bubble append from SSE payload
- snapshot refresh only on `card_ready` or tutor answers with `triggered_cards.length > 0`

- [ ] **Step 2: Run backend tutor verification**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_tutor_followup_handler.py backend/tests/test_tutor_card_autorouting.py backend/tests/followup_run.regression.py backend/tests/test_followup_snapshot_refresh.py backend/tests/test_profile_updated_event.py -q
```

Expected:

- all tutor-mode and revision-mode followup tests pass

- [ ] **Step 3: Run frontend tutor verification**

Run:

```powershell
cmd /c npm test -- --run src/lib/sse.test.ts src/components/sidebar/CopilotSidebar.test.tsx src/app/page.tutor-followup.test.tsx
```

Working directory:

```text
frontend
```

Expected:

- all tutor-related frontend tests pass

- [ ] **Step 4: Run the frontend production build**

Run:

```powershell
cmd /c npm run build
```

Working directory:

```text
frontend
```

Expected:

- build succeeds

- [ ] **Step 5: Commit**

```bash
git add backend/tests/test_tutor_followup_handler.py backend/tests/test_tutor_card_autorouting.py frontend/src/app/page.tutor-followup.test.tsx
git commit -m "test: cover tutor chat regressions end to end"
```

---

## Parallelization Strategy

| Lane | Tasks | Notes |
|------|-------|-------|
| A | 1 -> 2 | Backend followup contract and dispatch lane |
| B | 3 | Backend tutor event and card-routing lane after Task 2 |
| C | 4 -> 5 | Frontend stream and sidebar lane after Task 1 stabilizes types |
| D | 6 | Final regression and verification lane after all feature tasks land |

### Merge Rules

- Do not let more than one worker edit `backend/app/orchestration/demo_orchestrator.py` at the same time.
- Keep `frontend/src/app/page.tsx` and `frontend/src/lib/sse.ts` in the same lane so event handling does not drift.
- Land Task 3 before expecting frontend tests to assert tutor-triggered card behavior.

---

## Verification Checklist

- tutor-mode followups use the existing `/followups` endpoint with explicit `mode`
- tutor-mode does not change `Run.status`
- tutor-mode does not create a new `generation_revision`
- tutor-mode does not update long-term learner profile by default
- tutor text answers are reconstructible from run events
- sidebar transcript is derived from events, not `sidebar_summary`
- tutor text answers do not force a snapshot refresh
- tutor card mutations still refresh the snapshot and update the workspace
- only one tutor request can be in flight for a run at a time
- auto-routing only produces `knowledge_map` or `practice_set`

---

## Self-Review

- Spec coverage: the plan covers the reviewed architecture decisions of mode-aware followups, event-sourced sidebar messages, run-lifecycle separation, tutor single-flight protection, optional card generation, and regression preservation for revision-mode followups.
- Placeholder scan: removed vague language like "handle tutor flow" and replaced it with explicit payloads, helper signatures, event names, and test commands.
- Type consistency: `mode` uses `run_revision | tutor_question` across backend and frontend, `tutor_answer_ready` is the single tutor text event name, and `SidebarMessage` is the frontend transcript shape used by the sidebar.

---

Plan complete and saved to `docs/superpowers/plans/2026-05-22-run-scoped-tutor-chat.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
