# Scenario Fixtures

Scenario fixtures are the top-level manifests for replay and integration tests.
Each scenario should point to the request payload, the expected lifecycle, and
the SSE stream fixture that documents event order.

Recommended fields:

- `scenario_name`
- `description`
- `request`
- `expected_run`
- `expected_cards`
- `expected_event_sequence`
- `fixtures`

Keep scenarios small and explicit. Add a new file for cancel, regenerate, and
follow-up flows instead of overloading the happy-path sample.
