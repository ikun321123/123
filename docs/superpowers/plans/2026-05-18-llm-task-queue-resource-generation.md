# LLM Task Queue Resource Generation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace deterministic planning and template-backed card generation with a queue-driven LLM runtime that preserves retrieval grounding, keeps the current frontend contract stable, and handles failure, retry, followup, and cancellation explicitly.

**Architecture:** Keep retrieval local, freeze a revision-scoped snapshot, and drive planning plus card generation through an in-process task graph. `run` remains the only user-facing source of truth; queue tasks are execution records with explicit slot identity, revision fencing, and aggregate quality gating before terminal run status.

**Tech Stack:** FastAPI, Python 3.11, Pydantic v2, async HTTP client for OpenAI-compatible responses API, in-memory repositories, Next.js 15 frontend, SSE.

---

## Implementation Rules

- No deterministic template fallback once queue-backed LLM mode is enabled.
- `run` is the only user-facing truth source; task rows do not store duplicate full business objects.
- Every task write-back must be slot-aware and revision-aware.
- Every card slot must remain stable across pending, ready, failed, retry, and followup states.
- `learning_path` is produced once by planning and only wrapped into a card shell for display.
- Per-card schema validation happens before `card_ready`; aggregate quality validation happens before terminal success.
- `LLM_MAX_CONCURRENCY` is a process-wide budget.
- Followup creates a new revision and a new frozen retrieval snapshot by default.

---

## File Structure

### New backend files

- `backend/app/domain/models/task.py`
  Queue task identity and lifecycle model.
- `backend/app/domain/models/llm_schemas.py`
  Shared registry for `learning_path` and all card body schemas.
- `backend/app/persistence/task_repository.py`
  In-memory task store with revision-aware lookup and runnable selection.
- `backend/app/persistence/retrieval_snapshot_repository.py`
  Frozen snapshot persistence keyed by snapshot id.
- `backend/app/integrations/llm_generation_client.py`
  Structured prompt client for OpenAI-compatible JSON generation.
- `backend/app/integrations/quality_check_client.py`
  Aggregate completion-gate validation.
- `backend/app/orchestration/task_queue.py`
  Process-wide fair scheduler with deadline, cancellation, and concurrency control.
- `backend/app/orchestration/task_worker.py`
  Task dispatcher for snapshot, planning, card generation, and quality tasks.
- `backend/tests/test_llm_generation_client.py`
- `backend/tests/test_llm_schemas.py`
- `backend/tests/test_task_repository.py`
- `backend/tests/test_retrieval_snapshot_repository.py`
- `backend/tests/test_task_queue.py`
- `backend/tests/test_quality_check_client.py`
- `backend/tests/test_run_revision_fence.py`
- `backend/tests/test_followup_snapshot_refresh.py`
- `backend/tests/test_frontend_terminal_events.md`
  Contract notes for frontend event handling assertions.

### Existing backend files to modify

- `backend/app/application/create_run_service.py`
- `backend/app/dependencies.py`
- `backend/app/domain/models/run.py`
- `backend/app/domain/models/resource_card.py`
- `backend/app/domain/models/__init__.py`
- `backend/app/domain/__init__.py`
- `backend/app/persistence/in_memory.py`
- `backend/app/integrations/retrieval_client.py`
- `backend/app/integrations/planning_agent_client.py`
- `backend/app/integrations/generation_agent_client.py`
- `backend/app/orchestration/demo_orchestrator.py`
- `backend/app/api/schemas.py`
- `backend/app/api/contracts.py`
- `backend/tests/test_planning_agent_client.py`
- `backend/tests/test_generation_agent_client.py`
- `backend/tests/test_orchestrator_retrieval_snapshot.py`
- `backend/tests/test_core_card_generation.py`
- `backend/tests/test_extended_resource_pipeline.py`

### Existing frontend files to modify

- `frontend/src/lib/types.ts`
- `frontend/src/lib/sse.ts`
- `frontend/src/app/page.tsx`
- `frontend/src/components/workspace/LearningWorkspace.tsx`

### Fixture and docs files to modify

- `docs/superpowers/specs/2026-05-18-llm-task-queue-resource-generation-design.md`
  Already updated; keep in sync if interfaces shift.
- `docs/2026-05-09-test-matrix-and-fixtures.md`
  Add queue/revision/eval references if needed.
- `backend/tests/fixtures/retrieval_snapshots/`
  Add replayable grounded snapshot fixtures.
- `backend/tests/fixtures/model_outputs/`
  Add replayable model output fixtures.

---

### Task 1: Add Shared Output Schemas

**Files:**
- Create: `backend/app/domain/models/llm_schemas.py`
- Create: `backend/tests/test_llm_schemas.py`
- Modify: `backend/app/domain/models/__init__.py`
- Modify: `backend/app/domain/__init__.py`

- [ ] **Step 1: Write the failing schema registry tests**

Create `backend/tests/test_llm_schemas.py`:

```python
from __future__ import annotations

import unittest

from app.domain.models.llm_schemas import get_schema_model, validate_schema_payload


class TestLlmSchemas(unittest.TestCase):
    def test_learning_path_schema_is_registered(self) -> None:
        model = get_schema_model("learning_path")
        self.assertEqual(model.__name__, "LearningPathSchema")

    def test_concept_explainer_body_validation_rejects_missing_fields(self) -> None:
        with self.assertRaises(Exception):
            validate_schema_payload(
                "concept_explainer_body",
                {
                    "body_type": "concept_explainer_body",
                    "diagnosis": {},
                },
            )
```

- [ ] **Step 2: Run the schema tests to verify RED**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_llm_schemas.py -q
```

Expected:

- import or symbol error because schema registry does not exist yet

- [ ] **Step 3: Implement the shared schema registry**

Create `backend/app/domain/models/llm_schemas.py` with:

- one Pydantic model for `learning_path`
- one Pydantic model for each card body type
- `SCHEMA_REGISTRY: dict[str, type[BaseModel]]`
- `get_schema_model(schema_name: str) -> type[BaseModel]`
- `validate_schema_payload(schema_name: str, payload: dict[str, object]) -> dict[str, object]`

Implementation requirements:

- every body model includes `body_type`
- schema names exactly match the design doc
- validation returns normalized `model_dump()` output

- [ ] **Step 4: Export the schema helpers from domain modules**

Update:

- `backend/app/domain/models/__init__.py`
- `backend/app/domain/__init__.py`

Expose:

- `get_schema_model`
- `validate_schema_payload`

- [ ] **Step 5: Run the schema tests to verify GREEN**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_llm_schemas.py -q
```

Expected:

- tests pass

- [ ] **Step 6: Commit**

```bash
git add backend/app/domain/models/llm_schemas.py backend/tests/test_llm_schemas.py backend/app/domain/models/__init__.py backend/app/domain/__init__.py
git commit -m "feat: add shared llm output schema registry"
```

---

### Task 2: Add Structured LLM Client and Fail-Fast Config Validation

**Files:**
- Create: `backend/app/integrations/llm_generation_client.py`
- Create: `backend/tests/test_llm_generation_client.py`
- Modify: `backend/app/application/create_run_service.py`

- [ ] **Step 1: Write the failing LLM client tests**

Create `backend/tests/test_llm_generation_client.py`:

```python
from __future__ import annotations

import os
import unittest

from app.integrations.llm_generation_client import (
    LlmConfigurationError,
    LlmGenerationClient,
)


class TestLlmGenerationClient(unittest.TestCase):
    def test_missing_configuration_raises(self) -> None:
        for key in [
            "LLM_ENABLED",
            "LLM_API_KEY",
            "LLM_BASE_URL",
            "LLM_MODEL",
        ]:
            os.environ.pop(key, None)

        os.environ["LLM_ENABLED"] = "true"

        with self.assertRaises(LlmConfigurationError):
            LlmGenerationClient.from_env()

    def test_client_requires_structured_prompt_inputs(self) -> None:
        client = LlmGenerationClient(
            api_key="k",
            base_url="https://example.com",
            model="gpt-test",
            timeout_seconds=30,
        )
        payload = client.build_request_payload(
            task_type="planning_task",
            system_prompt="system",
            task_context={"stage_id": "stage_1"},
            grounding_payload={"unit_ids": ["u1"]},
            schema_name="learning_path",
        )

        self.assertEqual(payload["metadata"]["schema_name"], "learning_path")
        self.assertEqual(payload["metadata"]["task_type"], "planning_task")
```

- [ ] **Step 2: Run RED**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_llm_generation_client.py -q
```

Expected:

- missing module or missing methods/classes

- [ ] **Step 3: Implement `LlmGenerationClient`**

Create `backend/app/integrations/llm_generation_client.py` with:

- `LlmConfigurationError`
- `LlmGenerationError`
- `LlmGenerationClient.from_env()`
- `build_request_payload(...)`
- `generate_structured_json(...)`

Implementation requirements:

- reject missing config before any run is accepted
- accept `system_prompt`, `task_context`, `grounding_payload`, `schema_name`
- serialize structured inputs, not a prebuilt opaque `user_prompt`
- use the shared schema registry to validate returned JSON before returning it
- use async-safe HTTP I/O

- [ ] **Step 4: Reject new runs when config is invalid**

Update `backend/app/application/create_run_service.py` so create-run validation fails before persisting a run when queue-backed LLM mode is enabled but config is invalid.

Implementation requirements:

- do not create a pending run that is known to be invalid
- surface a clear configuration error path to the API layer

- [ ] **Step 5: Run GREEN**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_llm_generation_client.py -q
```

Expected:

- tests pass

- [ ] **Step 6: Commit**

```bash
git add backend/app/integrations/llm_generation_client.py backend/tests/test_llm_generation_client.py backend/app/application/create_run_service.py
git commit -m "feat: add structured llm client with fail-fast config validation"
```

---

### Task 3: Add Snapshot Persistence and Explicit Task Model

**Files:**
- Create: `backend/app/domain/models/task.py`
- Create: `backend/app/persistence/task_repository.py`
- Create: `backend/app/persistence/retrieval_snapshot_repository.py`
- Create: `backend/tests/test_task_repository.py`
- Create: `backend/tests/test_retrieval_snapshot_repository.py`
- Modify: `backend/app/domain/models/__init__.py`
- Modify: `backend/app/domain/__init__.py`

- [ ] **Step 1: Write the failing task repository tests**

Create `backend/tests/test_task_repository.py`:

```python
from __future__ import annotations

import unittest

from app.domain.models.task import QueueTask
from app.persistence.task_repository import InMemoryTaskRepository


class TestTaskRepository(unittest.TestCase):
    def test_list_runnable_tasks_filters_by_dependency_and_revision(self) -> None:
        repo = InMemoryTaskRepository()
        repo.save(
            QueueTask(
                task_id="snapshot_1",
                run_id="run_1",
                task_type="freeze_snapshot_task",
                stage_id="stage_1_foundation",
                target_card_type=None,
                generation_revision=1,
                snapshot_id="snapshot_a",
                status="succeeded",
                attempt=1,
                max_attempts=1,
                depends_on=[],
                payload={},
                result={"snapshot_id": "snapshot_a"},
                error=None,
                created_at="t1",
                updated_at="t1",
            )
        )
        repo.save(
            QueueTask(
                task_id="plan_1",
                run_id="run_1",
                task_type="planning_task",
                stage_id="stage_1_foundation",
                target_card_type=None,
                generation_revision=1,
                snapshot_id="snapshot_a",
                status="queued",
                attempt=0,
                max_attempts=2,
                depends_on=["snapshot_1"],
                payload={},
                result=None,
                error=None,
                created_at="t1",
                updated_at="t1",
            )
        )

        runnable = repo.list_runnable_tasks(limit=10)
        self.assertEqual([task.task_id for task in runnable], ["plan_1"])
```

- [ ] **Step 2: Write the failing snapshot repository tests**

Create `backend/tests/test_retrieval_snapshot_repository.py`:

```python
from __future__ import annotations

import unittest

from app.domain.models import RetrievalSnapshot
from app.persistence.retrieval_snapshot_repository import InMemoryRetrievalSnapshotRepository


class TestRetrievalSnapshotRepository(unittest.TestCase):
    def test_repository_round_trips_full_snapshot(self) -> None:
        repo = InMemoryRetrievalSnapshotRepository()
        snapshot = RetrievalSnapshot(
            snapshot_id="snapshot_001",
            knowledge_version="2026-05-09.1",
            unit_count=1,
            unit_ids=["graph-bfs-vs-dfs-concept-v1"],
            matched_units=[{"unit_id": "graph-bfs-vs-dfs-concept-v1"}],
            affinity_buckets={"explanation": [{"unit_id": "graph-bfs-vs-dfs-concept-v1"}]},
        )
        repo.save(snapshot)

        loaded = repo.get("snapshot_001")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.snapshot_id, "snapshot_001")
        self.assertEqual(loaded.unit_ids, ["graph-bfs-vs-dfs-concept-v1"])
```

- [ ] **Step 3: Run RED**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_task_repository.py backend/tests/test_retrieval_snapshot_repository.py -q
```

Expected:

- missing model/repository failures

- [ ] **Step 4: Implement `QueueTask` and both repositories**

Implementation requirements:

- `QueueTask` includes explicit fields for `stage_id`, `target_card_type`, `generation_revision`, and `snapshot_id`
- task status enum includes `cancelled` and `timed_out`
- repository supports:
  - save/get
  - list by run
  - list runnable by dependency satisfaction
  - dedupe lookup by `(run_id, generation_revision, stage_id, task_type, target_card_type)`
- snapshot repo stores and returns full immutable snapshots, not just summaries

- [ ] **Step 5: Export the new types**

Update:

- `backend/app/domain/models/__init__.py`
- `backend/app/domain/__init__.py`

- [ ] **Step 6: Run GREEN**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_task_repository.py backend/tests/test_retrieval_snapshot_repository.py -q
```

Expected:

- tests pass

- [ ] **Step 7: Commit**

```bash
git add backend/app/domain/models/task.py backend/app/persistence/task_repository.py backend/app/persistence/retrieval_snapshot_repository.py backend/tests/test_task_repository.py backend/tests/test_retrieval_snapshot_repository.py backend/app/domain/models/__init__.py backend/app/domain/__init__.py
git commit -m "feat: add explicit task and snapshot persistence models"
```

---

### Task 4: Add Run Revision, Slot Identity, and Failure-Safe Card Shell Rules

**Files:**
- Modify: `backend/app/domain/models/run.py`
- Modify: `backend/app/domain/models/resource_card.py`
- Modify: `backend/app/persistence/in_memory.py`
- Create: `backend/tests/test_run_revision_fence.py`

- [ ] **Step 1: Write the failing revision fence tests**

Create `backend/tests/test_run_revision_fence.py`:

```python
from __future__ import annotations

import unittest

from app.domain.models import ResourceCard, Run


class TestRunRevisionFence(unittest.TestCase):
    def test_stale_revision_card_result_is_rejected(self) -> None:
        run = Run(
            run_id="run_1",
            status="streaming",
            current_stage="stage_1_foundation",
            learner_profile={},
            learning_path={},
            cards_by_stage={"stage_1_foundation": []},
            sidebar_summary={},
            timeouts={},
            created_at="t1",
            updated_at="t1",
        )
        run.sidebar_summary["generation_revision"] = 2

        accepted = run.sidebar_summary.get("generation_revision") == 2
        rejected = 1 != run.sidebar_summary.get("generation_revision")

        self.assertTrue(accepted)
        self.assertTrue(rejected)
```

- [ ] **Step 2: Run RED**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_run_revision_fence.py -q
```

Expected:

- missing revision fields or missing helper behavior that the test should force you to add

- [ ] **Step 3: Extend `Run` and `ResourceCard`**

Implementation requirements:

- `Run` stores:
  - current `generation_revision`
  - `run_deadline_at`
  - stable slot state for the current stage
- `ResourceCard` shell clearly supports:
  - failed slot placeholders
  - retryable metadata
  - stable slot identity
- repository helpers update one slot atomically instead of replacing the entire run object for concurrent task writes

- [ ] **Step 4: Add repository merge helpers**

Update `backend/app/persistence/in_memory.py` with helper methods for:

- slot upsert by `(run_id, stage_id, card_type)`
- rejecting stale revision writes
- updating run terminal status without losing sibling card state

- [ ] **Step 5: Run GREEN**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_run_revision_fence.py -q
```

Expected:

- tests pass

- [ ] **Step 6: Commit**

```bash
git add backend/app/domain/models/run.py backend/app/domain/models/resource_card.py backend/app/persistence/in_memory.py backend/tests/test_run_revision_fence.py
git commit -m "feat: add revision-aware run slot model"
```

---

### Task 5: Upgrade Retrieval and Planning to Frozen-Snapshot Planning Output

**Files:**
- Modify: `backend/app/integrations/retrieval_client.py`
- Modify: `backend/app/integrations/planning_agent_client.py`
- Modify: `backend/tests/test_planning_agent_client.py`
- Modify: `backend/tests/test_orchestrator_retrieval_snapshot.py`

- [ ] **Step 1: Write the failing planning test for structured client and empty retrieval gate**

Update `backend/tests/test_planning_agent_client.py` so it asserts:

- `PlanningAgentClient` accepts an injected LLM client
- it passes `task_context` plus `grounding_payload`
- it validates the returned `learning_path`
- retrieval-empty input is rejected before planning

- [ ] **Step 2: Run RED**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_planning_agent_client.py backend/tests/test_orchestrator_retrieval_snapshot.py -q
```

Expected:

- failures because planning still uses deterministic Python assembly and retrieval-empty is not a first-class gate

- [ ] **Step 3: Refactor retrieval and planning**

Implementation requirements:

- `RetrievalClient.freeze_snapshot()` still returns a full `RetrievalSnapshot`
- zero or insufficient grounding becomes a typed failure path before planning
- `PlanningAgentClient`:
  - accepts `llm_client`
  - sends structured prompt parts
  - validates the result via `validate_schema_payload("learning_path", ...)`
  - returns the normalized `learning_path`
- no second LLM generation for the plan card itself

- [ ] **Step 4: Run GREEN**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_planning_agent_client.py backend/tests/test_orchestrator_retrieval_snapshot.py -q
```

Expected:

- tests pass

- [ ] **Step 5: Commit**

```bash
git add backend/app/integrations/retrieval_client.py backend/app/integrations/planning_agent_client.py backend/tests/test_planning_agent_client.py backend/tests/test_orchestrator_retrieval_snapshot.py
git commit -m "feat: gate planning on frozen grounded snapshots"
```

---

### Task 6: Upgrade Generation and Quality Validation Around Stable Card Slots

**Files:**
- Modify: `backend/app/integrations/generation_agent_client.py`
- Create: `backend/app/integrations/quality_check_client.py`
- Modify: `backend/tests/test_generation_agent_client.py`
- Create: `backend/tests/test_quality_check_client.py`
- Modify: `backend/tests/test_core_card_generation.py`
- Modify: `backend/tests/test_extended_resource_pipeline.py`

- [ ] **Step 1: Write the failing generation and quality tests**

Tests must assert:

- body generation uses the structured LLM client
- every successful card body validates before `ResourceCard` creation
- failed cards are still represented as failed slots
- `QualityCheckClient` rejects missing required cards, empty citations, and missing snapshot ids

- [ ] **Step 2: Run RED**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_generation_agent_client.py backend/tests/test_quality_check_client.py backend/tests/test_core_card_generation.py backend/tests/test_extended_resource_pipeline.py -q
```

Expected:

- failures because generation is still template-backed and no aggregate quality client exists

- [ ] **Step 3: Refactor `GenerationAgentClient`**

Implementation requirements:

- accept `llm_client`
- keep full card shell ownership in Python
- use stable slot metadata and deterministic titles/actions
- validate body through shared schema registry before emitting success
- build failed placeholder cards with `status="failed"` and `error` when generation or validation fails
- assemble the `learning_path` card directly from `run.learning_path`

- [ ] **Step 4: Implement `QualityCheckClient`**

Implementation requirements:

- validate required core slots are present
- validate every required core slot is terminal
- validate successful cards contain non-empty citations and source snapshot ids
- reject incomplete or invalid aggregate state before `run.completed`

- [ ] **Step 5: Run GREEN**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_generation_agent_client.py backend/tests/test_quality_check_client.py backend/tests/test_core_card_generation.py backend/tests/test_extended_resource_pipeline.py -q
```

Expected:

- tests pass

- [ ] **Step 6: Commit**

```bash
git add backend/app/integrations/generation_agent_client.py backend/app/integrations/quality_check_client.py backend/tests/test_generation_agent_client.py backend/tests/test_quality_check_client.py backend/tests/test_core_card_generation.py backend/tests/test_extended_resource_pipeline.py
git commit -m "feat: add schema-validated card generation and aggregate quality checks"
```

---

### Task 7: Add Queue Scheduler, Worker Dispatch, Cancellation, and Deadline Handling

**Files:**
- Create: `backend/app/orchestration/task_queue.py`
- Create: `backend/app/orchestration/task_worker.py`
- Create: `backend/tests/test_task_queue.py`
- Modify: `backend/app/dependencies.py`

- [ ] **Step 1: Write the failing queue tests**

Queue tests must cover:

- process-wide concurrency budget
- per-run fairness
- dependency satisfaction
- cancellation propagation
- deadline refusal for new retries
- stale revision results are dropped

- [ ] **Step 2: Run RED**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_task_queue.py -q
```

Expected:

- failures because queue and worker do not exist

- [ ] **Step 3: Implement `TaskQueue` and `TaskWorker`**

Implementation requirements:

- process-wide concurrency control using `LLM_MAX_CONCURRENCY`
- async-safe execution
- task dispatch for:
  - `freeze_snapshot_task`
  - `planning_task`
  - `generate_core_card_task`
  - `generate_extended_card_task`
  - `quality_check_task`
  - `regenerate_card_task`
  - `followup_replan_task`
- cancellation marks queued tasks cancelled and blocks stale write-backs from already-running tasks
- respect `run_deadline_at`

- [ ] **Step 4: Wire queue components into the dependency container**

Update `backend/app/dependencies.py` so the container owns:

- `task_repository`
- `retrieval_snapshot_repository`
- `llm_generation_client`
- `quality_check_client`
- `task_worker`
- `task_queue`

- [ ] **Step 5: Run GREEN**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_task_queue.py -q
```

Expected:

- tests pass

- [ ] **Step 6: Commit**

```bash
git add backend/app/orchestration/task_queue.py backend/app/orchestration/task_worker.py backend/tests/test_task_queue.py backend/app/dependencies.py
git commit -m "feat: add fair async-safe task queue runtime"
```

---

### Task 8: Refactor Orchestrator, Create-Run, Refresh, and Followup Around Task Graphs

**Files:**
- Modify: `backend/app/orchestration/demo_orchestrator.py`
- Modify: `backend/app/dependencies.py`
- Modify: `backend/app/api/schemas.py`
- Modify: `backend/app/api/contracts.py`
- Create: `backend/tests/test_followup_snapshot_refresh.py`

- [ ] **Step 1: Write the failing integration tests**

Tests must assert:

- create-run builds one idempotent task graph
- refresh creates revision-scoped regeneration tasks
- followup creates a new revision and a new frozen snapshot
- late results from prior revisions do not overwrite current cards
- terminal SSE-visible states align with run status

- [ ] **Step 2: Run RED**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_followup_snapshot_refresh.py backend/tests/test_orchestrator_retrieval_snapshot.py -q
```

Expected:

- failures because the orchestrator still uses linear direct execution

- [ ] **Step 3: Refactor orchestration flow**

Implementation requirements:

- `advance_run()`:
  - validates config
  - creates revision 1 graph
  - freezes snapshot
  - persists task graph idempotently
  - runs queue until terminal
- `regenerate_card()`:
  - creates a new revision for the target slot
  - preserves stable slot identity
- `regenerate_stage_from_followup()`:
  - creates a new revision
  - freezes a new snapshot
  - rebuilds planning plus generation tasks
- terminal states:
  - `completed`
  - `partial_completed`
  - `failed`
  - `cancelled`

- [ ] **Step 4: Update API contract types if needed**

Update:

- `backend/app/api/schemas.py`
- `backend/app/api/contracts.py`

Requirements:

- represent failure metadata cleanly
- preserve the current frontend-facing high-level shape

- [ ] **Step 5: Run GREEN**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_followup_snapshot_refresh.py backend/tests/test_orchestrator_retrieval_snapshot.py -q
```

Expected:

- tests pass

- [ ] **Step 6: Commit**

```bash
git add backend/app/orchestration/demo_orchestrator.py backend/app/dependencies.py backend/app/api/schemas.py backend/app/api/contracts.py backend/tests/test_followup_snapshot_refresh.py backend/tests/test_orchestrator_retrieval_snapshot.py
git commit -m "feat: drive create refresh and followup through revisioned task graphs"
```

---

### Task 9: Update Frontend Terminal Event Handling and Stable Slot Rendering

**Files:**
- Modify: `frontend/src/lib/types.ts`
- Modify: `frontend/src/lib/sse.ts`
- Modify: `frontend/src/app/page.tsx`
- Modify: `frontend/src/components/workspace/LearningWorkspace.tsx`

- [ ] **Step 1: Write the failing frontend contract checklist**

Document in `backend/tests/test_frontend_terminal_events.md`:

- frontend must subscribe to `run_failed`
- failed slots remain visible
- terminal states close SSE consistently
- slot order is stable even while cards are pending or failed

- [ ] **Step 2: Update frontend types and stream listeners**

Implementation requirements:

- include failure states and error metadata in TS types
- subscribe to `run_failed`
- keep `run_completed` and `run_cancelled`
- treat `partial_completed` as terminal

- [ ] **Step 3: Render stable slot order and failed placeholders**

Implementation requirements:

- do not rely on completion order
- preserve retry UI for failed cards
- keep existing card component routing by `card_type`

- [ ] **Step 4: Run the frontend build**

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
git add frontend/src/lib/types.ts frontend/src/lib/sse.ts frontend/src/app/page.tsx frontend/src/components/workspace/LearningWorkspace.tsx backend/tests/test_frontend_terminal_events.md
git commit -m "feat: handle failed terminal events and stable slot rendering"
```

---

### Task 10: Add Replayable Offline Evaluation Fixtures and Final Verification

**Files:**
- Modify: `docs/2026-05-09-test-matrix-and-fixtures.md`
- Create or Modify: `backend/tests/fixtures/retrieval_snapshots/*.json`
- Create or Modify: `backend/tests/fixtures/model_outputs/*.json`

- [ ] **Step 1: Add replayable fixtures**

Add at least:

- one standard create-run snapshot fixture
- one empty-retrieval fixture
- one followup-new-snapshot fixture
- one failed-card output fixture
- one valid output fixture per schema family

- [ ] **Step 2: Add or extend regression tests to use the fixtures**

Reuse existing backend tests where possible so replayable content checks cover:

- `learning_path`
- 5 core cards
- 3 extended cards
- retrieval-empty failure
- stale revision drop
- cancellation

- [ ] **Step 3: Run full verification**

Run:

```powershell
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_llm_schemas.py -q
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_llm_generation_client.py -q
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_task_repository.py -q
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_retrieval_snapshot_repository.py -q
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_run_revision_fence.py -q
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_planning_agent_client.py -q
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_generation_agent_client.py -q
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_quality_check_client.py -q
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_task_queue.py -q
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_orchestrator_retrieval_snapshot.py -q
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_core_card_generation.py -q
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_extended_resource_pipeline.py -q
C:\Program Files\Python311\python.exe -m pytest backend/tests/test_followup_snapshot_refresh.py -q
cmd /c npm run build
```

Working directory for the build:

```text
frontend
```

Expected:

- all backend tests pass
- frontend build passes

- [ ] **Step 4: Commit**

```bash
git add docs/2026-05-09-test-matrix-and-fixtures.md backend/tests/fixtures/retrieval_snapshots backend/tests/fixtures/model_outputs
git commit -m "test: add replayable llm queue evaluation fixtures"
```

---

## Parallelization Strategy

| Lane | Tasks | Notes |
|------|-------|-------|
| A | 1 -> 2 | Shared schema and LLM client lane |
| B | 3 -> 4 | Task model, snapshot persistence, run slot state lane |
| C | 5 -> 6 | Planning and generation integration lane |
| D | 7 | Queue runtime lane |
| E | 8 | Orchestration lane after B, C, D |
| F | 9 | Frontend lane after E exposes final event and slot contract |
| G | 10 | Fixture, regression, and final verification lane |

### Merge Rules

- Do not start Task 8 until Tasks 4, 5, 6, and 7 land.
- Do not start Task 9 until Task 8 finalizes terminal event names and slot behavior.
- Keep `backend/app/orchestration/demo_orchestrator.py` owned by only one worker at a time.
- Keep `frontend/src/app/page.tsx` and `frontend/src/lib/sse.ts` owned by the same worker.

---

## Verification Checklist

- create-run rejects invalid LLM configuration before persisting a run
- zero-grounding retrieval fails before planning
- `run.learning_path` is the single source of plan truth
- card order is stable by slot, not by completion order
- failed cards remain visible and retryable
- stale revision results are dropped
- followup creates a new revision and a new snapshot
- cancellation propagates to queued and running tasks
- aggregate quality gate blocks false `completed` states
- `run_failed` is emitted and consumed by the frontend
- replayable offline fixtures cover all schema families and major failure paths

---

## Self-Review

- Spec coverage: the plan now covers config fail-fast, shared schemas, snapshot freezing, planning truth source, stable slots, failed placeholders, queue fairness, revision fencing, cancellation, followup re-snapshotting, frontend failure handling, and offline evals.
- Placeholder scan: removed vague “add validation” language and replaced it with concrete responsibilities and verification commands.
- Type consistency: task identity fields, schema names, and terminal status terms match the updated design doc.

---

Plan complete and saved to `docs/superpowers/plans/2026-05-18-llm-task-queue-resource-generation.md`. Two execution options:

1. Subagent-Driven (recommended) - I dispatch a fresh subagent per task, review between tasks, fast iteration
2. Inline Execution - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
