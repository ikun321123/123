# Live GLM Regression Test Design

## Goal

Add an automated regression test that catches real `glm-5.1` card-body schema drift in the live generation path without forcing normal unit-test runs to require provider credentials.

## Problem

Existing tests cover:

- prompt construction
- schema validation
- mocked LLM response normalization
- deterministic in-memory pipeline behavior

They do not catch the specific class of failures we saw on 2026-05-21, where the real model returned structurally valid JSON but with the wrong business shape, such as:

- schema-named wrapper objects
- `answer` wrappers
- extra top-level fields like `card_type` or `schema_name`
- custom field names that bypass prompt intent but fail backend schema validation

## Options Considered

### 1. Optional live `unittest` regression

Pros:

- stays inside the existing backend test suite
- easy to run locally with one command
- easiest long-term maintenance path

Cons:

- requires explicit gating so normal test runs do not hang or fail

### 2. Standalone regression script

Pros:

- simple control flow

Cons:

- separate from the main test suite
- easier to forget over time

### 3. Mix live mode into existing integration tests

Pros:

- fewer files

Cons:

- blurs mocked and live-test responsibilities
- harder to debug when failures happen

## Chosen Approach

Use option 1: a separate live `unittest` file that is skipped by default and only runs when explicitly enabled.

## Test Shape

Create:

- `backend/tests/test_live_glm_card_generation.py`

Test framework:

- Python `unittest`

Runtime gating:

- run only when `LIVE_LLM_REGRESSION=true`
- require `LLM_ENABLED=true`
- require non-empty `LLM_API_KEY`
- require non-empty `LLM_BASE_URL`
- require non-empty `LLM_MODEL`

If any requirement is missing, the test must call `skipTest(...)` with a clear reason.

## Execution Path

The test should use the real in-process backend dependency graph instead of HTTP:

- `container.create_run_service()`
- `container.orchestrator.advance_run(...)`
- `container.run_repository.get_by_run_id(...)`

This keeps the live LLM dependency while avoiding a separate requirement that a dev server already be running.

## Assertions

The test must:

1. create a run with a prompt that exercises both core and extended cards
2. wait for the run to reach a terminal state
3. require final run status `completed`
4. inspect `cards_by_stage["stage_1_foundation"]`
5. require these card types to exist and be `ready`:
   - `knowledge_map`
   - `practice_set`
   - `extension_reading`
   - `project_brief`
   - `media_asset`

Helpful failure output must include:

- `run_id`
- final run status
- failure metadata if present
- any missing required card types
- any required card types that are present but not `ready`

## Timeout and Polling

The test should use a helper that polls the run repository until terminal status with:

- timeout: `180` seconds
- polling interval: `1` second

Terminal states:

- `completed`
- `failed`
- `partial_completed`
- `cancelled`

Timeout failure should raise with the `run_id` and the last observed status.

## Isolation

The test should use a unique idempotency key per run, for example based on a timestamp.

The test should not modify existing fixtures or mocked tests.

## Developer UX

Expected manual run command:

```powershell
$env:LIVE_LLM_REGRESSION='true'
$env:LLM_ENABLED='true'
$env:LLM_API_KEY='...'
$env:LLM_BASE_URL='https://open.bigmodel.cn/api/paas/v4'
$env:LLM_API_STYLE='chat_completions'
$env:LLM_MODEL='glm-5.1'
./backend/.venv/Scripts/python -m unittest backend.tests.test_live_glm_card_generation
```

## Non-Goals

- do not add this live test to always-on CI
- do not replace existing mocked unit tests
- do not depend on an already running HTTP server
- do not validate exact card text content beyond the schema-sensitive regression surface

## Success Criteria

We can run one explicit test command and get a stable pass/fail signal for the exact live regression that previously allowed `planning_task` to succeed while card bodies failed schema validation.
