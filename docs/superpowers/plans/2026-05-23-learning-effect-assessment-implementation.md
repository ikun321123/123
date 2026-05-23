# Learning Effect Assessment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a first-version learning effect assessment loop that records practice attempts and resource feedback, computes rule-based assessment results, asynchronously enriches them with LLM diagnosis, and renders the results in the learner profile experience.

**Architecture:** Keep `run` as the source of truth for current assessment state. Record practice and feedback as separate assessment input events, compute rule scores synchronously on write, persist `assessment_summary` onto the run snapshot, and only sync long-term student profile when stable thresholds are crossed. Frontend gets a minimal input path for answers and feedback plus an assessment panel on the run profile page.

**Tech Stack:** FastAPI, in-memory repositories, existing dependency container, Next.js App Router, React 19, Vitest, unittest/pytest-style backend tests.

---

## File Structure

### Backend create

- `backend/app/domain/models/assessment.py`
  Defines serialized assessment summary, diagnosis status, and helper constructors.
- `backend/app/domain/models/learning_event.py`
  Defines serialized assessment input event payloads for practice attempts and resource feedback.
- `backend/app/persistence/learning_event_repository.py`
  Stores assessment events by run with filtering helpers for recent practice and feedback windows.
- `backend/app/application/recompute_assessment_service.py`
  Aggregates recent events, computes rule scores, writes `run.assessment_summary`, and applies threshold-based profile sync.
- `backend/app/application/record_practice_attempt_service.py`
  Validates and records one practice attempt, then triggers assessment recompute.
- `backend/app/application/record_resource_feedback_service.py`
  Validates and records one resource feedback submission, then triggers assessment recompute.
- `backend/app/integrations/assessment_diagnosis_client.py`
  Generates diagnosis fields from structured assessment inputs and supports non-blocking fallback states.
- `backend/tests/test_learning_event_repository.py`
  Repository coverage for run-scoped storage and recent-window reads.
- `backend/tests/test_recompute_assessment_service.py`
  Rule scoring, diagnosis status, threshold sync, and no-history-explosion behavior.
- `backend/tests/test_assessment_controllers.py`
  Controller coverage for the new assessment endpoints.

### Backend modify

- `backend/app/domain/models/run.py`
  Add `assessment_summary` to model state, mapping, and serialization.
- `backend/app/domain/models/__init__.py`
  Export new assessment model types if needed by existing imports.
- `backend/app/persistence/in_memory.py`
  Preserve `assessment_summary` in run repository round-trips.
- `backend/app/api/contracts.py`
  Add practice attempt handler, resource feedback handler, and assessment reader protocols.
- `backend/app/api/schemas.py`
  Add request and response schemas for assessment summary, practice attempts, and resource feedback.
- `backend/app/api/dependencies.py`
  Add dependency accessors for the new handlers/readers.
- `backend/app/api/runs_controller.py`
  Add `POST /practice-attempts`, `POST /resource-feedback`, and `GET /assessment`.
- `backend/app/dependencies.py`
  Wire repositories, services, diagnosis client, and API adapters into the dependency container.
- `backend/app/main.py`
  Bind new API services into `ApiServices`.
- `backend/tests/test_runs_controller.py`
  Keep existing run tests passing after service wiring expansion.

### Frontend create

- `frontend/src/components/cards/PracticeAttemptForm.tsx`
  Minimal question answer submission UI with local pending/error state.
- `frontend/src/components/profile/AssessmentPanel.tsx`
  Top-level assessment shell for metrics, diagnosis, and recommendations.
- `frontend/src/components/profile/AssessmentMetricCard.tsx`
  Small visual block for score/risk display.
- `frontend/src/components/profile/AssessmentAdjustmentList.tsx`
  Displays recommended next steps.
- `frontend/src/components/profile/ResourceFeedbackForm.tsx`
  Minimal feedback submission UI.
- `frontend/src/components/profile/AssessmentPanel.test.tsx`
  Rendering coverage for ready, pending, and empty assessment states.
- `frontend/src/components/cards/PracticeAttemptForm.test.tsx`
  Submission behavior coverage.
- `frontend/src/components/profile/ResourceFeedbackForm.test.tsx`
  Submission behavior coverage.

### Frontend modify

- `frontend/src/lib/types.ts`
  Add assessment types and payload types.
- `frontend/src/lib/api.ts`
  Add `getRunAssessment`, `submitPracticeAttempt`, and `submitResourceFeedback`.
- `frontend/src/components/cards/PracticeSetCard.tsx`
  Mount the minimal answer submission form beside question content.
- `frontend/src/components/profile/LearnerProfilePage.tsx`
  Accept assessment data and render assessment + feedback sections below profile content.
- `frontend/src/app/runs/[runId]/profile/page.tsx`
  Load run snapshot, student profile, and assessment together; wire submit handlers and refresh.

## Implementation Tasks

### Task 1: Add backend assessment models and run persistence

**Files:**
- Create: `backend/app/domain/models/assessment.py`
- Create: `backend/app/domain/models/learning_event.py`
- Modify: `backend/app/domain/models/run.py`
- Modify: `backend/app/persistence/in_memory.py`
- Test: `backend/tests/test_learning_event_repository.py`
- Test: `backend/tests/test_recompute_assessment_service.py`

- [ ] **Step 1: Write the failing model and persistence tests**

Add tests that assert:

- a run can round-trip with `assessment_summary`
- learning events can be stored and filtered by run
- recent-window filtering can distinguish practice and feedback events

Test targets to add:

```python
def test_run_repository_preserves_assessment_summary() -> None:
    ...

def test_learning_event_repository_lists_recent_practice_events() -> None:
    ...

def test_learning_event_repository_lists_recent_feedback_events() -> None:
    ...
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
C:\Users\26719\Desktop\work\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_learning_event_repository.py backend/tests/test_recompute_assessment_service.py -q
```

Expected:

- failures because repository/model files and fields do not exist yet

- [ ] **Step 3: Add assessment and learning event models**

Implement:

- `AssessmentSummary` as a typed dict/dataclass-style serialization helper with:
  - `knowledge_mastery`
  - `resource_fit_score`
  - `learning_risk_level`
  - `weak_knowledge_tags`
  - `recommended_resource_types`
  - `recommended_plan_adjustments`
  - `diagnosis_status`
  - `llm_diagnosis`
  - `adjustment_rationale`
  - `student_facing_summary`
  - `updated_at`
- `LearningEvent` as a typed event mapping with payload passthrough

- [ ] **Step 4: Extend run persistence for `assessment_summary`**

Update `Run` and `InMemoryRunRepository` so:

- `assessment_summary` survives `from_mapping()` / `to_dict()`
- existing runs still deserialize when the field is missing

- [ ] **Step 5: Run tests to verify they pass**

Run:

```bash
C:\Users\26719\Desktop\work\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_learning_event_repository.py backend/tests/test_recompute_assessment_service.py -q
```

Expected:

- assessment summary and event repository persistence tests pass

- [ ] **Step 6: Commit**

```bash
git add backend/app/domain/models/assessment.py backend/app/domain/models/learning_event.py backend/app/domain/models/run.py backend/app/persistence/in_memory.py backend/tests/test_learning_event_repository.py backend/tests/test_recompute_assessment_service.py
git commit -m "feat: add assessment models and persistence"
```

### Task 2: Add learning event repository and synchronous rule scoring service

**Files:**
- Create: `backend/app/persistence/learning_event_repository.py`
- Create: `backend/app/application/recompute_assessment_service.py`
- Modify: `backend/app/persistence/__init__.py`
- Test: `backend/tests/test_learning_event_repository.py`
- Test: `backend/tests/test_recompute_assessment_service.py`

- [ ] **Step 1: Write the failing service tests**

Cover:

- recent 5 practice attempts drive `knowledge_mastery`
- recent 5 feedback items drive `resource_fit_score`
- diagnosis stays `pending` before async enrichment
- student profile sync only occurs when thresholds change

Representative tests:

```python
def test_recompute_assessment_uses_recent_five_practice_attempts() -> None:
    ...

def test_recompute_assessment_marks_diagnosis_pending_without_blocking() -> None:
    ...

def test_recompute_assessment_only_syncs_student_profile_on_threshold_change() -> None:
    ...
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
C:\Users\26719\Desktop\work\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_learning_event_repository.py backend/tests/test_recompute_assessment_service.py -q
```

Expected:

- failures because repository/service logic does not exist yet

- [ ] **Step 3: Implement the repository and scoring service**

Implement:

- repository methods:
  - `append(event)`
  - `list_by_run(run_id)`
  - `list_recent_practice(run_id, limit=5)`
  - `list_recent_feedback(run_id, limit=5)`
- `RecomputeAssessmentService` methods:
  - aggregate recent events
  - compute `knowledge_mastery`
  - compute `resource_fit_score`
  - compute `learning_risk_level`
  - derive weak tags and recommended resource types
  - write `diagnosis_status="pending"` until diagnosis refresh completes
  - update `learner_profile`
  - only sync student profile if stable-threshold drift is detected

- [ ] **Step 4: Keep student profile sync bounded**

Make threshold sync explicit in code:

- only write when weak topics materially change
- only write when resource preference materially changes
- never append student history on every practice answer

- [ ] **Step 5: Run tests to verify they pass**

Run:

```bash
C:\Users\26719\Desktop\work\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_learning_event_repository.py backend/tests/test_recompute_assessment_service.py -q
```

Expected:

- recent-window and threshold-sync tests pass

- [ ] **Step 6: Commit**

```bash
git add backend/app/persistence/learning_event_repository.py backend/app/application/recompute_assessment_service.py backend/app/persistence/__init__.py backend/tests/test_learning_event_repository.py backend/tests/test_recompute_assessment_service.py
git commit -m "feat: add rule-based assessment recompute service"
```

### Task 3: Add diagnosis client and assessment write/read application services

**Files:**
- Create: `backend/app/integrations/assessment_diagnosis_client.py`
- Create: `backend/app/application/record_practice_attempt_service.py`
- Create: `backend/app/application/record_resource_feedback_service.py`
- Test: `backend/tests/test_recompute_assessment_service.py`
- Test: `backend/tests/test_assessment_controllers.py`

- [ ] **Step 1: Write the failing diagnosis and record-service tests**

Add coverage for:

- diagnosis client can return fallback pending/failed states cleanly
- record services append events then call recompute
- recompute still returns assessment when diagnosis generation fails

Representative tests:

```python
def test_record_practice_attempt_returns_rule_scores_when_diagnosis_fails() -> None:
    ...

def test_record_resource_feedback_appends_event_and_recomputes() -> None:
    ...
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
C:\Users\26719\Desktop\work\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_recompute_assessment_service.py backend/tests/test_assessment_controllers.py -q
```

Expected:

- failures because record services and diagnosis client do not exist

- [ ] **Step 3: Implement diagnosis client with non-blocking contract**

Implement a diagnosis client that:

- accepts structured scores and summaries
- returns `ready` fields on success
- returns `failed` status on generation failure
- never prevents rule scores from being stored

- [ ] **Step 4: Implement record services**

Implement:

- `RecordPracticeAttemptService.execute(...)`
- `RecordResourceFeedbackService.execute(...)`

Both should:

- validate run existence
- append an assessment input event
- call `RecomputeAssessmentService`
- optionally request async diagnosis refresh
- return the latest persisted `assessment_summary`

- [ ] **Step 5: Run tests to verify they pass**

Run:

```bash
C:\Users\26719\Desktop\work\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_recompute_assessment_service.py backend/tests/test_assessment_controllers.py -q
```

Expected:

- record services behave correctly and diagnosis failure does not break assessment

- [ ] **Step 6: Commit**

```bash
git add backend/app/integrations/assessment_diagnosis_client.py backend/app/application/record_practice_attempt_service.py backend/app/application/record_resource_feedback_service.py backend/tests/test_recompute_assessment_service.py backend/tests/test_assessment_controllers.py
git commit -m "feat: add assessment record services and diagnosis client"
```

### Task 4: Expose assessment APIs and wire dependencies

**Files:**
- Modify: `backend/app/api/contracts.py`
- Modify: `backend/app/api/schemas.py`
- Modify: `backend/app/api/dependencies.py`
- Modify: `backend/app/api/runs_controller.py`
- Modify: `backend/app/dependencies.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_assessment_controllers.py`
- Test: `backend/tests/test_runs_controller.py`

- [ ] **Step 1: Write the failing controller tests**

Add controller tests for:

- `POST /practice-attempts`
- `POST /resource-feedback`
- `GET /assessment`
- 404/503 behavior when services are absent

Representative tests:

```python
def test_get_run_assessment_returns_serialized_assessment() -> None:
    ...

def test_post_practice_attempt_returns_latest_assessment() -> None:
    ...
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
C:\Users\26719\Desktop\work\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_assessment_controllers.py backend/tests/test_runs_controller.py -q
```

Expected:

- failures because contracts, schemas, and routes are missing

- [ ] **Step 3: Add API contracts and schemas**

Add protocol types and schemas for:

- practice attempt request
- resource feedback request
- assessment response
- assessment reader / write handlers

- [ ] **Step 4: Wire routes and dependency container**

Update:

- `runs_controller.py` with the three assessment endpoints
- `dependencies.py` to expose handler getters
- app dependency container and `ApiServices` binding in `main.py`

- [ ] **Step 5: Run tests to verify they pass**

Run:

```bash
C:\Users\26719\Desktop\work\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_assessment_controllers.py backend/tests/test_runs_controller.py -q
```

Expected:

- new routes serialize correctly and old run-list tests keep passing

- [ ] **Step 6: Commit**

```bash
git add backend/app/api/contracts.py backend/app/api/schemas.py backend/app/api/dependencies.py backend/app/api/runs_controller.py backend/app/dependencies.py backend/app/main.py backend/tests/test_assessment_controllers.py backend/tests/test_runs_controller.py
git commit -m "feat: add assessment API endpoints"
```

### Task 5: Extend frontend types, APIs, and profile-page assessment display

**Files:**
- Modify: `frontend/src/lib/types.ts`
- Modify: `frontend/src/lib/api.ts`
- Modify: `frontend/src/components/profile/LearnerProfilePage.tsx`
- Create: `frontend/src/components/profile/AssessmentPanel.tsx`
- Create: `frontend/src/components/profile/AssessmentMetricCard.tsx`
- Create: `frontend/src/components/profile/AssessmentAdjustmentList.tsx`
- Create: `frontend/src/components/profile/AssessmentPanel.test.tsx`
- Modify: `frontend/src/components/profile/LearnerProfilePage.test.tsx`
- Modify: `frontend/src/app/runs/[runId]/profile/page.tsx`

- [ ] **Step 1: Write the failing frontend assessment tests**

Cover:

- assessment panel renders ready scores
- pending diagnosis still renders rule scores
- learner profile page renders assessment section when available

Representative tests:

```tsx
it("renders assessment scores even when diagnosis is pending", () => {
  ...
});
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
cd frontend && npm test -- --run AssessmentPanel.test.tsx LearnerProfilePage.test.tsx
```

Expected:

- failures because assessment UI and types do not exist

- [ ] **Step 3: Add frontend assessment types and API helpers**

Add:

- `AssessmentSummary`
- `PracticeAttemptPayload`
- `ResourceFeedbackPayload`
- `getRunAssessment`
- `submitPracticeAttempt`
- `submitResourceFeedback`

- [ ] **Step 4: Build the assessment panel and page wiring**

Update the profile route so it:

- loads snapshot, student profile, and assessment
- passes assessment into `LearnerProfilePage`
- allows later refresh after answer/feedback submissions

Update `LearnerProfilePage` so it:

- renders the existing profile grid
- keeps history
- adds an assessment section below the profile content

- [ ] **Step 5: Run tests to verify they pass**

Run:

```bash
cd frontend && npm test -- --run AssessmentPanel.test.tsx LearnerProfilePage.test.tsx
```

Expected:

- assessment rendering tests pass

- [ ] **Step 6: Commit**

```bash
git add frontend/src/lib/types.ts frontend/src/lib/api.ts frontend/src/components/profile/LearnerProfilePage.tsx frontend/src/components/profile/AssessmentPanel.tsx frontend/src/components/profile/AssessmentMetricCard.tsx frontend/src/components/profile/AssessmentAdjustmentList.tsx frontend/src/components/profile/AssessmentPanel.test.tsx frontend/src/components/profile/LearnerProfilePage.test.tsx frontend/src/app/runs/[runId]/profile/page.tsx
git commit -m "feat: render assessment panel on learner profile page"
```

### Task 6: Add minimal practice-answer and resource-feedback input flows

**Files:**
- Create: `frontend/src/components/cards/PracticeAttemptForm.tsx`
- Create: `frontend/src/components/cards/PracticeAttemptForm.test.tsx`
- Create: `frontend/src/components/profile/ResourceFeedbackForm.tsx`
- Create: `frontend/src/components/profile/ResourceFeedbackForm.test.tsx`
- Modify: `frontend/src/components/cards/PracticeSetCard.tsx`
- Modify: `frontend/src/components/profile/LearnerProfilePage.tsx`
- Modify: `frontend/src/app/runs/[runId]/profile/page.tsx`

- [ ] **Step 1: Write the failing input-flow tests**

Cover:

- answer form validates and submits one practice attempt
- feedback form validates and submits one resource feedback item
- profile page refreshes assessment after success

Representative tests:

```tsx
it("submits a practice attempt and shows pending state", async () => {
  ...
});

it("submits feedback and refreshes assessment state", async () => {
  ...
});
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
cd frontend && npm test -- --run PracticeAttemptForm.test.tsx ResourceFeedbackForm.test.tsx
```

Expected:

- failures because forms and submission wiring do not exist

- [ ] **Step 3: Build minimal answer and feedback forms**

Implement:

- a compact answer form for each practice question
- a compact feedback form that can live on the profile page
- local pending / success / error states

- [ ] **Step 4: Wire submissions back to the profile page**

Update the route/page state so successful submissions:

- call the new API helpers
- refresh local assessment state
- keep the page usable if diagnosis is still pending

- [ ] **Step 5: Run tests to verify they pass**

Run:

```bash
cd frontend && npm test -- --run PracticeAttemptForm.test.tsx ResourceFeedbackForm.test.tsx LearnerProfilePage.test.tsx
```

Expected:

- minimal interaction flow works and assessment refresh path is covered

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/cards/PracticeAttemptForm.tsx frontend/src/components/cards/PracticeAttemptForm.test.tsx frontend/src/components/profile/ResourceFeedbackForm.tsx frontend/src/components/profile/ResourceFeedbackForm.test.tsx frontend/src/components/cards/PracticeSetCard.tsx frontend/src/components/profile/LearnerProfilePage.tsx frontend/src/app/runs/[runId]/profile/page.tsx
git commit -m "feat: add minimal assessment input flows"
```

### Task 7: Run end-to-end verification and document failure-path behavior

**Files:**
- Modify: `backend/tests/test_assessment_controllers.py`
- Modify: `backend/tests/test_recompute_assessment_service.py`
- Modify: `frontend/src/components/profile/AssessmentPanel.test.tsx`
- Modify: `frontend/src/components/cards/PracticeAttemptForm.test.tsx`
- Modify: `frontend/src/components/profile/ResourceFeedbackForm.test.tsx`

- [ ] **Step 1: Add final failure-path tests**

Cover:

- diagnosis failure leaves rule scores intact
- missing run returns 404
- pending diagnosis state renders clearly
- student profile history does not grow for every answer

- [ ] **Step 2: Run backend verification**

Run:

```bash
C:\Users\26719\Desktop\work\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_learning_event_repository.py backend/tests/test_recompute_assessment_service.py backend/tests/test_assessment_controllers.py -q
```

Expected:

- all new assessment backend tests pass

- [ ] **Step 3: Run frontend verification**

Run:

```bash
cd frontend && npm test -- --run AssessmentPanel.test.tsx PracticeAttemptForm.test.tsx ResourceFeedbackForm.test.tsx LearnerProfilePage.test.tsx
```

Expected:

- all assessment UI and interaction tests pass

- [ ] **Step 4: Run targeted smoke verification**

Run:

```bash
C:\Users\26719\Desktop\work\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_runs_controller.py backend/tests/test_student_profiles_controller.py -q
```

Expected:

- pre-existing route behavior still passes after assessment wiring

- [ ] **Step 5: Commit**

```bash
git add backend/tests/test_learning_event_repository.py backend/tests/test_recompute_assessment_service.py backend/tests/test_assessment_controllers.py frontend/src/components/profile/AssessmentPanel.test.tsx frontend/src/components/cards/PracticeAttemptForm.test.tsx frontend/src/components/profile/ResourceFeedbackForm.test.tsx frontend/src/components/profile/LearnerProfilePage.test.tsx
git commit -m "test: verify assessment loop and failure paths"
```

## ASCII Diagrams To Preserve In Code

Add inline ASCII diagram comments in:

- `backend/app/application/recompute_assessment_service.py`
  - show practice/feedback aggregation -> rule scoring -> diagnosis refresh -> threshold sync
- `backend/app/domain/models/run.py`
  - show `run -> learner_profile -> assessment_summary` state attachment
- `frontend/src/app/runs/[runId]/profile/page.tsx`
  - show page load and refresh flow for snapshot/profile/assessment

## Failure Mode Matrix

| Codepath | Realistic failure | Test planned? | Error handling planned? | User-visible? |
|---|---|---|---|---|
| `POST /practice-attempts` | missing run or stale run id | yes | yes | yes |
| `POST /resource-feedback` | invalid feedback payload | yes | yes | yes |
| `RecomputeAssessmentService` | no recent events or empty windows | yes | yes | yes |
| diagnosis refresh | LLM unavailable or schema mismatch | yes | yes | yes |
| student profile sync | threshold logic incorrectly writes every time | yes | yes | yes |
| profile page load | assessment request fails while snapshot succeeds | yes | yes | yes |

## NOT in Scope

- Click, dwell-time, and scroll analytics.
  Rationale: intentionally deferred to keep first-version data collection narrow.
- Automatic full `learning_path` rewrites.
  Rationale: first version should recommend adjustments without rewriting core orchestration.
- Class-level or cohort-level analytics.
  Rationale: current architecture is run-centered and student-centered only.

## What Already Exists

- Existing learner profile page and history components are reused.
  Reuse: yes.
- Existing student profile persistence and history semantics are reused with stricter threshold sync.
  Reuse: yes, but avoid per-answer writes.
- Existing run snapshot route and API service binding pattern are reused.
  Reuse: yes.
- Existing practice set card rendering is reused as the display shell for minimal answer submission.
  Reuse: yes, with scoped extension rather than rewrite.

## Worktree Parallelization Strategy

| Step | Modules touched | Depends on |
|------|----------------|------------|
| Backend models and persistence | `backend/app/domain/models`, `backend/app/persistence` | - |
| Backend assessment services and diagnosis | `backend/app/application`, `backend/app/integrations` | Backend models and persistence |
| Backend API wiring | `backend/app/api`, `backend/app/dependencies` | Backend assessment services and diagnosis |
| Frontend assessment display | `frontend/src/lib`, `frontend/src/components/profile`, `frontend/src/app/runs` | Backend API wiring |
| Frontend input flows | `frontend/src/components/cards`, `frontend/src/components/profile`, `frontend/src/app/runs` | Backend API wiring |
| Assessment tests finalization | `backend/tests`, `frontend/src/**/*.test.tsx` | Corresponding backend/frontend work |

Parallel lanes:

- Lane A: Backend models and persistence -> Backend assessment services and diagnosis -> Backend API wiring
- Lane B: Frontend assessment display (after Lane A contracts are stable)
- Lane C: Frontend input flows (after Lane A contracts are stable)
- Lane D: Assessment tests finalization follows each lane’s implementation

Execution order:

- Launch Lane A first.
- After Lane A stabilizes request/response contracts, launch Lane B and Lane C in parallel.
- Merge both frontend lanes, then run Lane D verification.

Conflict flags:

- Lanes B and C both touch `frontend/src/components/profile` and `frontend/src/app/runs`; coordinate carefully or sequence if merge pressure grows.

## Self-Review

- Spec coverage: the plan covers minimal answer/feedback inputs, synchronous rule scoring, asynchronous diagnosis, threshold-based student sync, persisted assessment reads, profile-page rendering, and targeted tests for failure paths.
- Placeholder scan: no `TODO`, `TBD`, or “implement later” placeholders remain.
- Type consistency: assessment field names are consistent with the revised spec (`assessment_summary`, `diagnosis_status`, practice/resource payload names).

Plan complete and saved to `docs/superpowers/plans/2026-05-23-learning-effect-assessment-implementation.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
