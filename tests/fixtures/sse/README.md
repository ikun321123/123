# SSE Fixtures

Store SSE samples as JSON Lines (`.jsonl`) with one event object per line.
This keeps replay tooling simple and makes event ordering easy to diff.

Recommended per-line shape:

- `event`
- `data`

The `data` object should stay close to the backend SSE contract. Avoid packing
multiple logical events into one line.
