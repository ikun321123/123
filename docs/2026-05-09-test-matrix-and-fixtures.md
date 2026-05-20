# Replayable Offline Evaluation Fixtures

Date: 2026-05-09
Status: READY

## Fixture Layout

```text
backend/tests/fixtures/
  retrieval_snapshots/
    create_run_snapshot.json
    empty_retrieval_snapshot.json
    followup_new_snapshot.json
  model_outputs/
    learning_path_valid.json
    concept_explainer_valid.json
    knowledge_map_valid.json
    knowledge_map_failed.json
    practice_set_valid.json
    code_demo_valid.json
    extension_reading_valid.json
    project_brief_valid.json
    media_asset_valid.json
```

## Rules

- Retrieval snapshots must be replayable `RetrievalSnapshot` mappings.
- Model output fixtures must validate against the live schema registry.
- Failed-card fixtures should stay intentionally invalid for the success path.

## Coverage Targets

- `learning_path`
- 5 core cards
- 3 extended cards
- retrieval-empty failure
- stale revision drop
- cancellation

## Notes

- Keep fixture names descriptive and revision-aware.
- Prefer extending existing tests over creating a separate replay harness.
- The existing backend regression suite already covers orchestration, stale-write fencing, and cancellation.
