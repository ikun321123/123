# LLM Task Queue Resource Generation Design

> Scope: upgrade the current learning-package pipeline from template-backed planning and card generation into a queue-driven, LLM-backed runtime that requires real model configuration and produces both core and extended resources.

## Goal

Replace the remaining template-based planning and resource body generation with a task-queue-driven LLM orchestration layer that:

- requires valid LLM configuration
- runs planning and generation as queue tasks
- preserves retrieval grounding through snapshot-backed citations
- supports 5 core resources plus 3 extended competition resources
- keeps the current frontend contract stable enough to avoid a full UI rewrite

## What Already Exists

The current system already has useful building blocks:

- `RetrievalClient` performs real local retrieval over the course knowledge corpus
- `RetrievalSnapshot` is a real runtime artifact
- `PlanningAgentClient` exists, but still uses deterministic local logic
- `GenerationAgentClient` exists, but still uses deterministic local templates
- `DemoRunOrchestrator` drives the current run lifecycle
- the frontend renders core cards and extended cards by `card_type`

This means the project is no longer at “all mock data,” but it is not yet using a real LLM for content generation.

## Problem Statement

The biggest remaining gap is that planning and resource bodies are still produced by Python template code instead of real LLM calls. That creates three issues:

1. The “multi-agent” story is structurally true but still weak at the generation layer.
2. Resource content is predictable and rigid, so personalization depth is limited.
3. The current orchestrator still mixes lifecycle control with too much direct execution logic.

## Non-Goals

This design intentionally does **not** solve everything at once.

- no Redis, Celery, RabbitMQ, or external queue infrastructure in phase 1
- no multi-process worker deployment in phase 1
- no fallback to deterministic templates when LLM config is missing
- no production observability stack
- no full profile-agent rewrite in the same phase

## Hard Constraints

These are design commitments, not suggestions.

1. If LLM configuration is missing, the system must fail explicitly.
2. Planning and generation must go through a unified LLM client.
3. Queue tasks must be modeled explicitly, not hidden inside the orchestrator.
4. `run` remains the source of truth for user-facing state.
5. Retrieval grounding remains mandatory; generated cards must still cite snapshot-backed units.

## Resolved Engineering Decisions

These review decisions are part of the design, not optional follow-up notes.

1. `run` stays the only user-facing source of truth. `task.result` may store audit metadata or references, but not a second full copy of cards or learning paths.
2. Queue writes must be atomic at the slot level. Workers may not overwrite the whole `Run` object after parallel execution starts.
3. Every task must carry explicit target identity, not just a generic payload. At minimum: `stage_id`, `target_card_type` when relevant, `generation_revision`, and frozen snapshot reference data.
4. Task graph creation must be idempotent. Retried create/followup requests must not enqueue duplicate tasks for the same run, slot, and revision.
5. Refresh, followup, and initial generation all use the same queue model.
6. Every new generation wave increments a `generation_revision`. Late results from older revisions must be discarded instead of overwriting newer state.
7. Followup defaults to a new revision plus a newly frozen retrieval snapshot.
8. Retrieval grounding gets an explicit gate. If the frozen snapshot has insufficient matched units, the run fails before planning starts.
9. `learning_path` has one true source: the planning task output stored on `run.learning_path`. The `learning_path` card is a system-assembled presentation wrapper around that object, not a second independently generated plan.
10. Card ordering must be stable by predefined slot, not by task completion order.
11. Failed cards keep their slot with `status="failed"` and structured `error` metadata so the UI can render failure and retry affordances.
12. Per-card schema and citation validation happens before `card_ready` is emitted. Final quality checking is an aggregate gate, not the first place invalid cards are discovered.
13. `quality_check_task` is part of the completion gate. A run cannot be `completed` until all completion-gating tasks are terminal and the aggregate quality check passes.
14. Cancellation must propagate to queued and running tasks. Task state therefore needs an explicit cancelled terminal path.
15. `LLM_MAX_CONCURRENCY` is a process-wide budget in phase 1, not a per-run budget.
16. The in-process queue must use async-safe worker execution so LLM calls do not block SSE, cancellation, or sibling runs.
17. The output schemas for `learning_path` and every card body must be shared code assets with one registry reused by the LLM client, agent clients, and quality checks.
18. LLM-backed generation requires offline replayable evaluation fixtures in addition to unit and integration tests.

## Runtime Architecture

The target runtime becomes:

```text
CreateRunService
  -> RunOrchestrator
    -> RetrievalClient
    -> TaskQueue
      -> PlanningWorker
        -> PlanningAgentClient
          -> LlmGenerationClient
      -> GenerationWorker
        -> GenerationAgentClient
          -> LlmGenerationClient
      -> QualityWorker
        -> QualityCheckClient
```

## Core Principle

The orchestrator should stop doing generation work itself. Its job becomes:

- initialize run state
- freeze retrieval snapshot
- create a task graph
- invoke queue execution
- translate task outcomes into run state and SSE events

That keeps orchestration readable and makes planning / generation replaceable.

## LLM Configuration

The backend must require these environment variables:

- `LLM_ENABLED=true`
- `LLM_API_KEY`
- `LLM_BASE_URL`
- `LLM_MODEL=gpt-5.4`
- `LLM_TIMEOUT_SECONDS=45`
- `LLM_MAX_CONCURRENCY=3`

### Failure Rule

If `LLM_ENABLED=true` and any required config is missing, new runs must be rejected immediately with a clear configuration error before task graph creation. No template fallback is allowed.

## LLM Interface Layer

Add a unified client:

- `backend/app/integrations/llm_generation_client.py`

Responsibilities:

- validate required config
- perform OpenAI-compatible HTTP requests
- apply per-request timeout
- extract JSON response content
- raise structured errors on transport or schema failure

Suggested interface:

```python
result = llm_client.generate_structured_json(
    task_type="planning_task",
    system_prompt="...",
    task_context={...},
    grounding_payload={...},
    schema_name="learning_path",
)
```

The client owns transport, timeout, provider response parsing, and schema registry lookup. Planning and generation clients still own prompt semantics and translate domain inputs into `task_context` plus `grounding_payload`.

## Task Model

The queue needs one explicit task model used across all worker types.

Suggested fields:

- `task_id`
- `run_id`
- `task_type`
- `stage_id`
- `target_card_type`
- `generation_revision`
- `snapshot_id`
- `status`
- `attempt`
- `max_attempts`
- `depends_on`
- `payload`
- `result`
- `error`
- `created_at`
- `updated_at`

### Task Statuses

- `queued`
- `running`
- `succeeded`
- `failed`
- `blocked`
- `cancelled`
- `timed_out`

### Task Types

- `planning_task`
- `freeze_snapshot_task`
- `generate_core_card_task`
- `generate_extended_card_task`
- `quality_check_task`
- `regenerate_card_task`
- `followup_replan_task`

## Task Dependency Graph

The first version should use this dependency model:

```text
planning_task
  -> generate_core_card_task x 5
  -> generate_extended_card_task x 3
  -> quality_check_task
```

More precisely:

- `freeze_snapshot_task` has no dependencies
- `planning_task` depends on `freeze_snapshot_task`
- the `learning_path` object is produced by `planning_task`
- the `learning_path` card is assembled from the planning output and does not run a second independent planning LLM call
- all other core card tasks depend on `planning_task`
- all extended card tasks depend on `planning_task`
- `quality_check_task` depends on all required core card slots reaching a terminal state

Extended resource failures should not block core package completion.

## Queue Execution Strategy

Phase 1 uses an in-process queue executor.

Add:

- `backend/app/orchestration/task_queue.py`
- `backend/app/orchestration/task_worker.py`
- `backend/app/persistence/task_repository.py`
- `backend/app/domain/models/task.py`

### TaskQueue Responsibilities

- list runnable tasks
- enforce `depends_on`
- cap process-wide concurrency via `LLM_MAX_CONCURRENCY`
- keep per-run fairness so one run does not monopolize all slots
- dispatch tasks to the correct worker
- respect run deadlines, cancellation, and revision fences
- loop until run completion or fatal failure

### TaskWorker Responsibilities

- run one task
- call the correct client by `task_type`
- validate task revision before write-back
- persist result metadata or error
- update attempt count

## Planning Agent Design

`PlanningAgentClient` must move from deterministic assembly to LLM-backed structured generation.

Inputs:

- learner profile
- retrieval snapshot
- current stage id

Output:

- structured `learning_path`

The client should still own:

- prompt construction
- schema validation
- translation from raw model response to the internal path structure

It should no longer own:

- HTTP transport
- config validation

## Generation Agent Design

`GenerationAgentClient` must continue owning resource semantics, but generation moves from deterministic template code to LLM-backed schema generation.

It should generate:

### Core resources

- `learning_path`
- `concept_explainer`
- `knowledge_map`
- `practice_set`
- `code_demo`

### Extended resources

- `extension_reading`
- `project_brief`
- `media_asset`

Important rule:

The LLM only generates the **body payload**, not the full `ResourceCard` shell.

The surrounding system still owns:

- `card_id`
- `run_id`
- `stage_id`
- `card_type`
- `status`
- `priority`
- `title`
- `subtitle`
- `default_expanded`
- `retryable`
- `summary_tags`
- `actions`
- `error`
- citations and source snapshot ids

This keeps the contract stable and makes retries safer.

## Prompt Structure

Every LLM task should use a uniform structure:

1. `system_prompt`
2. `task_context`
3. `grounding_payload`

These are explicit client inputs, not just documentation conventions collapsed into one opaque string.

### PlanningTask Prompt

Grounding payload includes:

- learner profile
- retrieval snapshot summary
- matched unit list

Expected output:

- `learning_path`

### CoreCardTask Prompt

Grounding payload includes:

- learner profile
- retrieval snapshot
- learning path
- `card_type`

Expected output:

- card `body`

### ExtendedCardTask Prompt

Grounding payload includes:

- learner profile
- retrieval snapshot
- extended resource type

Expected output:

- extended card `body`

## Output Schema Rule

The LLM must return strict JSON matching one schema name:

- `learning_path`
- `concept_explainer_body`
- `knowledge_map_body`
- `practice_set_body`
- `code_demo_body`
- `extension_reading_body`
- `project_brief_body`
- `media_asset_body`

No free-form explanation outside the JSON body is allowed.

If JSON parsing fails or required fields are missing, the task fails.

## Failure and Retry Policy

Recommended defaults:

- `planning_task`: `max_attempts = 2`
- `generate_core_card_task`: `max_attempts = 2`
- `generate_extended_card_task`: `max_attempts = 1`
- `quality_check_task`: `max_attempts = 1`

### Retry-worthy errors

- timeout
- transient 5xx
- rate limiting
- invalid JSON
- schema-missing-field output

### Non-retry errors

- missing config
- invalid prompt construction
- missing required retrieval input
- broken internal schema wiring
- stale revision result

## Run-Level Outcome Rules

- retrieval snapshot failure or planning failure -> `run.failed`
- all required core slots must reach terminal state before the run may leave `streaming`
- all completion-gating tasks must be terminal before the run may enter any terminal state
- all required core slots succeed, all aggregate quality gates pass, and no non-critical slots fail -> `run.completed`
- required core slots succeed, aggregate quality gates pass, but one or more non-critical slots fail -> `run.partial_completed`
- any required core slot fails, quality gate fails, run deadline expires, or cancellation is finalized -> do not emit `run.completed`
- cancellation finalizes as `run.cancelled`

Extended resource failures should not block the main study package from completing.

## Quality Check Scope

Phase 1 quality checking can stay lightweight, but it is still a completion gate.

Two validation layers are required:

1. per-card validation before `card_ready`
2. aggregate quality validation after required slots are terminal

The `quality_check_task` should validate:

- required core cards exist
- card bodies are schema-valid
- citations are non-empty
- source snapshot ids are present
- failed card slots are represented explicitly when generation failed

This is enough for a first queue-backed phase without overbuilding.

## Frontend Impact

The frontend should not need a structural rewrite.

Expected changes:

- existing card rendering continues to work
- `run.status` may now spend longer in `streaming`
- failed slots remain visible with retryable error metadata
- frontend must listen for `run_failed` and other terminal failure events in addition to success and cancellation
- future task-level events can be summarized in the sidebar

The user-facing experience remains:

- one run
- one stage package
- streamed progression
- card-by-card rendering in stable slot order

## Testing Strategy

### 1. LLM Client Tests

- missing config fails immediately
- invalid JSON fails
- schema mismatch fails
- structured prompt inputs serialize correctly

### 2. Planning / Generation Tests

- planning client produces valid path structure
- generation client produces valid core and extended bodies

### 3. Task Queue Tests

- runnable task selection
- dependency blocking
- retry behavior
- concurrency cap logic
- cancellation propagation
- revision fence behavior
- idempotent task graph creation
- run deadline handling
- stable slot write-back behavior

### 4. Run Integration Tests

- planning task runs first
- core and extended tasks are scheduled
- successful tasks produce cards
- failure transitions set the correct run status
- failed cards remain in slot with retry metadata
- frontend-facing terminal events align with terminal run states

### 5. Offline Evaluation Baselines

- fixed learner profiles plus fixed retrieval snapshots for replayable planning/card generation checks
- recorded or fake model outputs for schema and content regression checks
- coverage for 5 core resources plus 3 extended resources
- retrieval-empty, stale-revision, cancellation, and followup-new-snapshot scenarios

## File Plan

### New files

- `backend/app/domain/models/task.py`
- `backend/app/domain/models/llm_schemas.py`
- `backend/app/persistence/task_repository.py`
- `backend/app/persistence/retrieval_snapshot_repository.py`
- `backend/app/integrations/llm_generation_client.py`
- `backend/app/integrations/quality_check_client.py`
- `backend/app/orchestration/task_queue.py`
- `backend/app/orchestration/task_worker.py`

### Existing files to modify

- `backend/app/application/create_run_service.py`
- `backend/app/dependencies.py`
- `backend/app/domain/models/run.py`
- `backend/app/domain/models/resource_card.py`
- `backend/app/orchestration/demo_orchestrator.py`
- `backend/app/integrations/planning_agent_client.py`
- `backend/app/integrations/generation_agent_client.py`
- `backend/app/integrations/retrieval_client.py`
- `backend/app/api/schemas.py`
- `frontend/src/lib/types.ts`
- `frontend/src/lib/sse.ts`
- `frontend/src/app/page.tsx`
- `frontend/src/components/workspace/LearningWorkspace.tsx`

## Delivery Order

1. Add shared output schemas, task model, snapshot persistence, and repository primitives
2. Add LLM config validation plus the structured LLM client
3. Define run/task terminal state contract, revision model, slot ordering, and frontend event contract
4. Upgrade `PlanningAgentClient` to LLM-backed generation with `run.learning_path` as the only plan source
5. Upgrade `GenerationAgentClient` to LLM-backed body generation with per-card validation and system-owned card shells
6. Add queue and worker execution with global concurrency control, cancellation propagation, deadlines, and fairness
7. Refactor orchestrator/create-run/followup/regenerate flows to build idempotent task graphs
8. Add frontend handling for failure, partial completion, stable slot rendering, and retry states
9. Add integration tests plus offline replayable evaluation baselines

## Risks

### Risk 1: Queue complexity outruns current repo maturity

Mitigation:

- keep queue in-process
- avoid external infrastructure in phase 1

### Risk 2: LLM instability makes generation flaky

Mitigation:

- strict schema validation
- conservative retries
- explicit failure states

### Risk 3: Prompt/schema drift across task types

Mitigation:

- centralize schema naming
- keep body-only outputs

## Recommended Next Step

Write a detailed implementation plan that maps this queue-backed LLM design into concrete file-level tasks, with tests before each execution step and with the resolved engineering decisions above treated as required constraints.
