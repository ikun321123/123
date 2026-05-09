# Integration Test Skeleton

Use this layer for tests that cross component boundaries:

- `api/` for HTTP semantics and resource flow assertions
- `orchestration/` for stage progression and retry/cancel propagation
- `streaming/` for SSE order, reconnect behavior, and retry event sequences
- `repositories/` for persistence round-trips and append ordering

Current sample:

- `streaming/test_happy_path_stream_scenario.py`

Suggested next files:

- `api/test_create_run_scenario.py`
- `api/test_cancel_run_scenario.py`
- `api/test_followup_submit_scenario.py`
- `streaming/test_regenerate_card_stream_scenario.py`
- `streaming/test_cancel_mid_generation_scenario.py`
