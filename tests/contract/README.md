# Contract Test Skeleton

Contract tests should lock down payload shape and enum/value expectations
without requiring full orchestration to run.

Current sample:

- `api/test_create_run_contract.py`

Suggested next files:

- `api/test_get_run_contract.py`
- `api/test_regenerate_card_contract.py`
- `sse/test_run_status_event_contract.py`
- `sse/test_card_failed_event_contract.py`
- `retrieval/test_snapshot_shape_contract.py`
- `cards/test_common_card_shell_contract.py`
