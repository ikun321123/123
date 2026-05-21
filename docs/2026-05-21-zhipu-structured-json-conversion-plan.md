# Zhipu Structured JSON Conversion Plan

Date: 2026-05-21
Status: APPROVED

## Context

The backend currently supports queue-backed structured generation through
`backend/app/integrations/llm_generation_client.py`.

For `responses` mode, the client expects a provider-native structured payload.
For `chat_completions` mode, the client currently assumes that
`choices[0].message.content` will already be a clean JSON string or object.

That assumption is too weak for Zhipu `chat/completions`.

Observed failure pattern:

- the model may return a top-level wrapper such as `{ "learning_path": { ... } }`
- the model may return JSON as a string rather than a parsed object
- the model may include provider-specific wrappers or content block shapes
- schema validation errors currently mix together provider-shape problems and
  real business-schema problems

The immediate goal is to make Zhipu `chat/completions` reliably convert into a
validated `dict[str, object]` before schema validation.

## Reference Flow

This plan intentionally reuses the *flow* from `C:\Users\26719\Desktop\DeepTutor`
rather than copying its whole provider stack.

Reusable ideas from DeepTutor:

- capability-gated `response_format`
- separation between provider response parsing and business validation
- explicit handling of reasoning-only content vs visible content
- strict "JSON object only" parsing helpers

We will not port DeepTutor's full multi-provider factory or routing system.

## Approved Engineering Decisions

1. The internal normalization contract is fixed as:

```text
raw provider payload -> normalized dict[str, object] | LlmGenerationError
```

2. `response_format` support must be decided in one central capability function.
   It must not be scattered across ad hoc `if` checks.

3. Wrapper compatibility must stay narrow and auditable.
   `{"learning_path": {...}}` is only unwrapped for the `learning_path` schema.

4. This work follows test-first order:
   failing tests first, implementation second.

5. Failure behavior is fail-closed:
   - known provider wrappers may be stripped
   - arbitrary prose + JSON mixtures are not silently accepted
   - `content=None` with `tool_calls` or reasoning-only output raises a clear error

## Target Pipeline

```text
HTTP response
  -> provider-specific extraction
  -> content normalization
  -> JSON object parse
  -> schema-specific compatibility shim
  -> pydantic validation
  -> normalized domain payload
```

## Scope

In scope:

- `backend/app/integrations/llm_generation_client.py`
- `backend/tests/test_llm_generation_client.py`
- `backend/app/integrations/planning_agent_client.py` prompt remains as first-line constraint
- `backend/.env.example` notes for Zhipu `chat_completions`

Not in scope:

- a full DeepTutor-style multi-provider framework
- silent field aliasing such as `stage_title -> label`
- unrelated streaming refactors
- schema registry redesign

## Implementation Plan

### Step 1: Add a response-shape test matrix

Expand `backend/tests/test_llm_generation_client.py` to cover:

- `message.content` is already a `dict`
- `message.content` is a valid JSON string
- `message.content` is a content-block array that can be reduced to text
- `message.content` contains known provider wrappers/tags around valid JSON
- `message.content` is `None` with reasoning-only output
- `message.content` is `None` with `tool_calls`
- top-level wrapped `{"learning_path": {...}}`
- invalid stage objects still fail schema validation after normalization

This test matrix is the acceptance contract for the conversion layer.

### Step 2: Split the parsing pipeline in `llm_generation_client`

Refactor `backend/app/integrations/llm_generation_client.py` into clear stages:

- `build_request_payload(...)`
- `_extract_provider_content(...)`
- `_normalize_content(...)`
- `_parse_json_object(...)`

Responsibilities:

- `_extract_provider_content(...)`
  Understands provider payload shape and extracts the content candidate.

- `_normalize_content(...)`
  Reduces dict/string/content-block variants into either a dict or a JSON string
  that is safe to parse.

- `_parse_json_object(...)`
  Parses JSON exactly once and enforces that the parsed value is an object.

### Step 3: Add centralized capability gating for `response_format`

Add one small capability function to decide whether a provider request may
include:

```json
{"response_format": {"type": "json_object"}}
```

First-pass rule:

- allow for the confirmed Zhipu `chat_completions` integration
- keep other `chat_completions` providers conservative unless explicitly added

This mirrors the DeepTutor pattern:
support is checked centrally, then passed through or stripped cleanly.

### Step 4: Implement strict content normalization

Normalization rules:

- if content is a `dict`, return it directly
- if content is a JSON string, strip only known provider wrappers/tags and parse it
- if content is a content-block array, join supported text blocks and parse the result
- if content is `None` and only reasoning/tool data is present, raise a clear
  `LlmGenerationError`
- do not silently accept arbitrary prose before or after JSON

The goal is to remove provider-shape noise, not to guess intent.

### Step 5: Add a tiny schema-specific compatibility shim

Before schema validation, add a narrow compatibility rule:

- when `schema_name == "learning_path"`
- and the top-level object has exactly one key named `learning_path`
- unwrap that inner object and continue

This shim is intentionally narrow.
It must not become a generic field-rewriting layer.

### Step 6: Keep prompt constraints as the first defense layer

The `planning_task` prompt in
`backend/app/integrations/planning_agent_client.py`
already constrains:

- top-level required fields
- valid `stages` fields
- no top-level `learning_path` wrapper

That prompt stays in place, but it is not the only safeguard.

### Step 7: Update docs and configuration notes

Update `backend/.env.example` comments to clarify:

- Zhipu uses `LLM_API_STYLE=chat_completions`
- `response_format.type=json_object` helps enforce valid JSON shape
- JSON shape does not replace business-schema validation
- schema failures after normalization are expected and actionable

## Failure Modes To Cover

For each new code path, ensure both behavior and user-visible failure are defined.

1. `message.content` is prose + JSON
   - expected behavior: fail clearly
   - test required: yes
   - silent failure allowed: no

2. `message.content` is a content-block array
   - expected behavior: normalize supported text blocks or fail clearly
   - test required: yes
   - silent failure allowed: no

3. `message.content` is `None` with reasoning only
   - expected behavior: fail clearly, do not treat reasoning as final content
   - test required: yes
   - silent failure allowed: no

4. generic unwrap logic touches unrelated schemas
   - expected behavior: impossible by construction
   - test required: yes
   - silent failure allowed: no

5. provider accepts `json_object` but still returns malformed content
   - expected behavior: fail at parse or schema validation with a clear message
   - test required: yes
   - silent failure allowed: no

## What Already Exists

- `backend/app/integrations/llm_generation_client.py`
  already contains the main request/response seam and should be refactored, not replaced.

- `backend/app/integrations/planning_agent_client.py`
  already contains strengthened prompt instructions for `learning_path`.

- `backend/app/domain/models/llm_schemas.py`
  already contains the strict schema registry and remains the final validation layer.

- `backend/tests/test_llm_generation_client.py`
  already has baseline tests for `chat_completions` payload shape and schema error surfacing.

## Order Of Execution

1. Add failing tests for response-shape coverage.
2. Add provider capability gating for `response_format`.
3. Refactor content extraction and normalization helpers.
4. Add the `learning_path`-specific unwrap shim.
5. Update `.env.example` notes.
6. Run the focused backend regression set.

## Acceptance Criteria

- Zhipu `chat/completions` responses normalize into `dict[str, object]`
  across the supported response shapes.
- provider-shape failures raise `LlmGenerationError` with clear cause.
- `learning_path` no longer fails solely because of a top-level wrapper.
- non-`learning_path` schemas are not silently rewritten.
- schema validation errors now reflect real contract mismatches, not provider noise.
