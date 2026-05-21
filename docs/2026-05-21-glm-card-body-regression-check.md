# 2026-05-21 GLM Card Body Regression Check

## Goal

Verify that the `glm-5.1` card generation path no longer fails on body-schema mismatches for extended and non-learning-path cards after tightening `GenerationAgentClient._generate_body()` prompts.

## Previous Failure Pattern

Earlier `backend/llm-debug.log` entries on 2026-05-21 showed repeated schema-shape failures for card bodies even after `planning_task` started succeeding:

- `knowledge_map_body` returned a custom top-level shape instead of the required schema fields.
- `practice_set_body` returned a schema-named wrapper object.
- `extension_reading_body` returned extra top-level fields such as `card_type`, `schema_name`, and `reading_sections`.
- `project_brief_body` returned `{"answer": "..."}`.
- `media_asset_body` returned `{"answer": {"media_asset_body": ...}}`.

## Fix Applied

The generation layer was tightened in `backend/app/integrations/generation_agent_client.py`:

- schema-specific prompt instructions now require exactly one top-level body object
- each body prompt names required fields explicitly
- each body prompt forbids common wrappers such as `answer`, `schema_name`, `card_type`, and schema-named envelopes
- each body prompt includes a minimal valid example
- a narrow unwrap step now tolerates the two wrapper patterns already observed in logs:
  - `{"<schema_name>": {...}}`
  - `{"answer": {"<schema_name>": {...}}}`

## Live Verification

Verified against the running backend at `http://127.0.0.1:8000`.

- Run id: `run_9a6bdb13ad79`
- Created at: `2026-05-21T14:00:05.549783Z`
- Completed at: `2026-05-21T14:02:21.882075Z`
- Final status: `completed`

Observed event progression:

- `snapshot_frozen`
- `path_ready`
- multiple `card_ready`
- `run_completed`

## Card Results

For `stage_1_foundation`, all relevant generated cards finished `ready`:

- `learning_path`
- `concept_explainer`
- `knowledge_map`
- `practice_set`
- `code_demo`
- `extension_reading`
- `project_brief`
- `media_asset`

The previously failing body families now validated successfully in the live run:

- `knowledge_map_body`
- `practice_set_body`
- `extension_reading_body`
- `project_brief_body`
- `media_asset_body`

## Log Evidence

Relevant success lines from `backend/llm-debug.log` for the verified run window:

- `2026-05-21 22:00:45` `planning_task` `learning_path` succeeded
- `2026-05-21 22:01:38` `card_generation_task` `extension_reading_body` succeeded
- `2026-05-21 22:01:39` `card_generation_task` `practice_set_body` succeeded
- `2026-05-21 22:01:42` `card_generation_task` `knowledge_map_body` succeeded
- `2026-05-21 22:02:09` `card_generation_task` `project_brief_body` succeeded
- `2026-05-21 22:02:20` `card_generation_task` `media_asset_body` succeeded

## Conclusion

As of 2026-05-21, the issue is no longer infra or model activation. The real `glm-5.1` path now completes the full planning and card-generation flow with schema-valid outputs for the card body families that were failing earlier the same day.
