# Tests

This directory is the shared test home for upcoming backend and frontend work.
The current goal is to establish a stable layout and fixture vocabulary before
the real product tests arrive.

## Layout

- `e2e/`
  End-to-end replay and regression coverage for full run lifecycles.
- `integration/`
  Multi-component tests for API flows, orchestration, streaming, and storage.
- `contract/`
  Shape and compatibility checks for API payloads, SSE events, retrieval
  snapshots, and resource cards.
- `unit/`
  Focused logic tests for guards, policies, serializers, and state transitions.
- `fixtures/`
  Versioned test assets that scenarios and replay tests can reuse.

## Fixture Folders

- `fixtures/scenarios/`
  Scenario manifests. Each file should tie together request payloads, expected
  run state, and any related SSE stream fixture.
- `fixtures/sse/`
  Event streams stored as JSON Lines. One event per line keeps replay simple.
- `fixtures/runs/`
  Frozen run snapshots for pending, streaming, completed, partial, failed, and
  cancelled states.
- `fixtures/learner_profiles/`
  Learner profile examples captured after profiling.
- `fixtures/retrieval_snapshots/`
  Frozen retrieval outputs with snapshot metadata and unit references.
- `fixtures/learning_plans/`
  Sample path and stage structures.
- `fixtures/cards/`
  Card payload examples across ready, failed, and regenerated states.
- `fixtures/model_outputs/`
  Raw model-shaped outputs used by replay tests when deterministic mocks are
  needed.

## Naming

- Scenario fixtures: `<scenario_name>.json`
- SSE fixtures: `<scenario_name>_stream.jsonl`
- Contract tests: `test_<resource>_contract.py`
- Integration tests: `test_<behavior>_scenario.py`

## Initial Skeleton

This scaffold intentionally includes lightweight sample assets instead of
binding to unfinished app code:

- `contract/api/test_create_run_contract.py`
  Validates the example create-run request and response fixture shapes.
- `integration/streaming/test_happy_path_stream_scenario.py`
  Validates that a scenario fixture references an existing SSE stream and keeps
  event order expectations explicit.
- `fixtures/scenarios/happy_path_tree_graph.json`
  Baseline happy-path scenario manifest for future replay work.
- `fixtures/sse/happy_path_tree_graph_stream.jsonl`
  Baseline SSE event sample for the same scenario.

## Follow-On Guidance

- Cancel flow tests should start from `cancel_mid_generation` scenario fixtures
  and assert `streaming -> cancelling -> cancelled`.
- Regenerate flow tests should keep the original run fixture and a retry stream
  fixture separate so workers can assert the retry event order clearly.
- Follow-up tests should introduce their own scenario fixtures instead of
  mutating the original happy-path sample. Treat each follow-up as a separate
  interaction manifest linked to the base run.

## References

- `docs/2026-05-09-test-matrix-and-fixtures.md`
- `docs/2026-05-09-backend-api-and-sse-contract.md`
