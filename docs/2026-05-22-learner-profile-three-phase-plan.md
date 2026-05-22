# Learner Profile Three-Phase Plan

Date: 2026-05-22
Status: Engineering reviewed

## Context

The current system already produces a run-scoped learner profile and exposes it
through the run snapshot payload.

Current profile flow:

```text
create run
  -> seed run.learner_profile
  -> orchestrator emits profile_ready
  -> frontend reads learner_profile from GET /api/runs/{run_id}
```

Current implementation anchors:

- `backend/app/application/create_run_service.py`
- `backend/app/domain/models/run.py`
- `backend/app/orchestration/demo_orchestrator.py`
- `backend/app/orchestration/task_worker.py`
- `frontend/src/lib/types.ts`
- `frontend/src/app/page.tsx`

What is missing:

- the profile shape is still loose and backend-owned
- there is no dedicated learner profile page in the frontend
- the profile is stored only inside a run
- followup currently appends `followup_message`, but does not apply a structured
  learner-profile patch

## Engineering Review Summary

### Step 0: Scope Challenge

This is the right amount of scope for one feature track if it stays split into
three phases:

1. stabilize the profile schema and show it
2. add long-term storage
3. add dynamic update behavior

The plan should not collapse these into one implementation batch. The biggest
risk is accidental coupling between profile schema refactors, new storage, and
followup orchestration changes.

### Architecture Findings

1. The new six-dimension profile shape must not break existing planning and
   generation code that currently reads `weak_topics` and
   `preferred_resource_style` directly from `run.learner_profile`.
   Recommendation: introduce a compatibility normalization layer rather than
   flipping every caller in one commit.

2. Long-term storage needs a stable `student_id` concept before any persistence
   work starts. Without that, "save profile" becomes "save anonymous run blob,"
   which is the wrong boundary.

3. Dynamic updates should be centralized in one service. The current followup
   logic is split across `demo_orchestrator.py` and `task_worker.py`. Profile
   patching should not be scattered across both files.

### Code Quality Findings

1. Frontend type safety is currently weak because
   `RunSnapshot.learner_profile` is `Record<string, unknown>`.
   The first phase should fix types before the new page is added.

2. Backend profile writes should move away from ad hoc dict literals over time.
   Phase 1 can still use mappings, but it should do so through one shared schema
   shape and helper functions.

3. The learner profile page should fetch through existing run APIs first.
   Do not introduce a separate profile API in phase 1 just to render a page.

### Test Findings

New code paths that need explicit coverage:

- run creation returns six-dimension profile data
- frontend profile page renders all six dimensions
- empty or partial profile data does not crash the page
- long-term profile storage can read/write by `student_id`
- creating a new run can inherit a prior student profile
- followup can produce a profile patch and persist it

### Performance Findings

1. Phase 1 should reuse the existing run snapshot fetch path. No extra SSE
   channel is needed for the profile page.

2. Phase 2 should keep profile history modest and append-only. Full event-style
   replay is unnecessary for the first persistence pass.

3. Phase 3 should update profile state once per accepted followup, not once per
   streamed card event.

## Approved Engineering Decisions

1. The feature will ship in three phases and each phase must be usable on its
   own.
2. Phase 1 remains run-scoped and uses the existing run snapshot API.
3. The profile schema will be explicit and typed on both frontend and backend.
4. A compatibility adapter will protect current agent code that still expects
   flat fields such as `weak_topics`.
5. Long-term profile persistence will introduce `student_id` before any
   cross-run storage behavior.
6. Dynamic profile updates will flow through one dedicated profile-update
   service, even if orchestrator code remains the trigger point.

## Target Data Model

### Canonical learner profile

```text
LearnerProfile
  major_background
  learning_goal
  knowledge_foundation
  weak_topics
  cognitive_style
  resource_preference
  common_mistakes?      optional
  time_budget?          optional
  last_updated_at?
```

Recommended dimension shape:

```text
LearnerProfileDimension
  value
  summary?
  evidence?
  updated_at?
```

### Compatibility requirement

The canonical schema can be nested, but existing planning/generation paths still
need derived access to:

- `weak_topics`
- `preferred_resource_style`
- `time_budget`

That means phase 1 needs one of these two patterns:

- store both canonical and derived fields during transition, or
- introduce helper functions that map canonical dimensions back into the flat
  values current code expects

Recommended choice: helper functions, because it avoids two sources of truth.

## Data Flow

### Phase 1 data flow

```text
POST /api/runs
  -> CreateRunService seeds canonical learner profile
  -> RunRepository stores run.learner_profile
  -> orchestrator emits profile_ready
  -> frontend fetches GET /api/runs/{run_id}
  -> learner profile page renders six dimensions
```

### Phase 2 data flow

```text
create run request
  -> resolve student_id
  -> load StudentProfile.latest_profile if present
  -> seed run.learner_profile from stored profile
  -> save run

run profile finalized
  -> upsert StudentProfile.latest_profile
  -> append profile_history entry
```

### Phase 3 data flow

```text
POST /api/runs/{run_id}/followups
  -> followup accepted
  -> ProfileUpdateService builds profile_patch
  -> update run.learner_profile
  -> update StudentProfile.latest_profile
  -> append profile_history entry
  -> emit profile_updated
  -> frontend refreshes profile view
```

## Phase Plan

## Phase 1: Six-Dimension Profile + Run-Scoped Profile Page

### Goal

Make learner profiles explicit, type-safe, and independently viewable without
changing the storage model yet.

### In Scope

- define the six-dimension learner profile shape
- update run snapshot typing
- render a dedicated learner profile page at the run level
- add a visible entry point from the main app page
- keep current planning/generation behavior working through compatibility helpers

### Files

Modify:

- `backend/app/application/create_run_service.py`
- `backend/app/orchestration/demo_orchestrator.py`
- `backend/app/orchestration/task_worker.py`
- `frontend/src/lib/types.ts`
- `frontend/src/app/page.tsx`

Create:

- `frontend/src/app/runs/[runId]/profile/page.tsx`
- `frontend/src/components/profile/LearnerProfilePage.tsx`
- `frontend/src/components/profile/LearnerProfileDimensionCard.tsx`
- `frontend/src/components/profile/learner-profile.module.css`

Optional create:

- `backend/app/domain/models/learner_profile.py`
- `frontend/src/lib/profile.ts`

### Implementation Notes

1. Keep phase 1 on top of `GET /api/runs/{run_id}`.
2. Do not add a student-profile API yet.
3. Add one helper on the backend to normalize profile reads for:
   - planning
   - retrieval snapshot freezing
   - generation
4. Update frontend type definitions before building the page.

### Acceptance Criteria

- a new run returns a six-dimension learner profile shape
- the main page links to `/runs/[runId]/profile`
- the profile page renders all six dimensions cleanly
- missing values render as empty state, not runtime errors
- existing planning and generation code continues to work

## Phase 2: Long-Term Student Profile Storage

### Goal

Promote learner profiles from run-local state to a reusable student-level
record.

### In Scope

- add `StudentProfile`
- introduce `student_id`
- allow new runs to inherit previously saved profile data
- persist latest profile plus a compact history

### Files

Modify:

- `backend/app/application/create_run_service.py`
- `backend/app/dependencies.py`
- `backend/app/main.py`
- `frontend/src/app/page.tsx`
- `frontend/src/lib/types.ts`

Create:

- `backend/app/domain/models/student_profile.py`
- `backend/app/persistence/student_profile_repository.py`
- `backend/app/application/get_student_profile_service.py`
- `backend/app/application/upsert_student_profile_service.py`
- `backend/app/api/student_profiles_controller.py`
- `backend/app/api/student_profile_schemas.py`

### API Surface

Recommended endpoints:

- `GET /api/student-profiles/{student_id}`
- `PUT /api/student-profiles/{student_id}`
- `GET /api/student-profiles/{student_id}/history`

### Implementation Notes

1. Start with in-memory repository behavior if needed to de-risk the shape.
2. Move to SQLite before calling this phase done for the contest build.
3. Keep run snapshots immutable enough for replay. A stored student profile
   should seed future runs, not rewrite old runs.

### Acceptance Criteria

- a student profile can be loaded by `student_id`
- a new run can inherit that student profile
- updating the latest profile does not mutate prior run snapshots
- a compact history record is stored alongside the latest profile

## Phase 3: Dynamic Profile Updates and History

### Goal

Make learner profiles evolve with followup instructions and expose that change
history in the frontend.

### In Scope

- define `profile_patch`
- apply profile updates during followup handling
- persist update history
- surface profile updates in the learner profile page

### Files

Modify:

- `backend/app/orchestration/demo_orchestrator.py`
- `backend/app/orchestration/task_worker.py`
- `frontend/src/app/runs/[runId]/profile/page.tsx`

Create:

- `backend/app/application/update_learner_profile_service.py`
- `frontend/src/components/profile/ProfileHistoryList.tsx`

Optional create:

- `backend/app/domain/services/profile_patch_builder.py`

### First-Pass Update Rules

Examples:

- "I want more code examples" -> update `resource_preference`
- "Graphs are weaker than trees for me" -> update `weak_topics`
- "Explain it more simply" -> update `cognitive_style`
- "I only have three days left" -> update `time_budget`
- "I am actually in electronic information engineering" -> update
  `major_background`

### Event Contract

Add:

- `profile_updated`

Expected frontend behavior:

- refresh profile page data
- highlight recently changed dimensions
- append a human-readable history row

### Acceptance Criteria

- a followup can update at least one learner profile dimension
- the run snapshot and student profile both reflect the update
- profile history records old value, new value, source, and timestamp
- the profile page can display recent changes without special-case hacks

## Test Plan

### Backend

Add focused coverage for:

- run creation returns canonical profile shape
- compatibility helper derives `weak_topics` and resource preferences correctly
- student profile repository get/upsert/history behavior
- create-run inheritance from `StudentProfile`
- followup-driven profile patch application
- `profile_updated` event emission

### Frontend

Add focused coverage for:

- learner profile page loading state
- success state with all six dimensions
- partial/missing dimension fallback
- profile page link visibility from the main run view
- history rendering after dynamic update support lands

### Test Diagram

```text
entry points
  -> POST /api/runs
      -> create canonical profile
      -> store in run
      -> render profile page

  -> GET /api/runs/{run_id}
      -> return typed learner_profile

  -> GET /api/student-profiles/{student_id}
      -> return latest_profile + history

  -> POST /api/runs/{run_id}/followups
      -> build profile_patch
      -> update run + student profile
      -> emit profile_updated
```

## Risks and Mitigations

### Risk 1: Breaking current agent code during schema migration

Mitigation:

- add compatibility helpers first
- move readers one seam at a time
- keep regression coverage around planning and generation

### Risk 2: Two sources of truth between run profile and student profile

Mitigation:

- define run profile as per-run snapshot
- define student profile as latest reusable state
- only seed future runs from student profile, never back-edit historical runs

### Risk 3: Followup logic becoming split-brain

Mitigation:

- route all structured profile mutation through one update service
- keep orchestrator responsible for timing, not patch semantics

### Risk 4: Overbuilding phase 1

Mitigation:

- phase 1 stays on the run API only
- no new persistence layer
- no behavior inference from clicks or analytics yet

## NOT in Scope

- full authentication and real user account management
- multi-user authorization rules
- behavioral analytics-driven profile inference from clicks, dwell time, or quiz
  telemetry in the first pass
- rewriting existing planning/generation agents around a new domain object in one
  migration
- profile-specific SSE channel separate from the current run stream

## Delivery Order

1. Phase 1: canonical schema + typed frontend + run profile page
2. Phase 2: `student_id` + student profile storage + run inheritance
3. Phase 3: profile patching + update history + frontend change display

## Final Recommendation

Proceed with the three-phase plan as written above.

The safe implementation posture is:

- phase 1 proves the UI and schema
- phase 2 introduces the right persistence boundary
- phase 3 adds dynamic intelligence on top of a stable model

This is the most boring architecture that still satisfies the contest need,
which is exactly what we want here.
