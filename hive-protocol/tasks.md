# HiveProtocol Build Tasks

This checklist tracks the work needed to turn the v0.1 protocol into a protocol library with conformance tests. Keep `spec/protocol.md` as the source of truth while building.

## Phase 0: Spec Lock

- [x] Review `spec/protocol.md` for final MVP enum names and lifecycle rules.
- [x] Confirm disclosure defaults and per-field override behavior.
- [x] Decide whether MVP supports only `global` discovery or also `event` and `network` scopes.
- [x] Confirm the provider-independent structured-output contract for agent turns.
- [x] Decide canonical machine-readable schema location (`schemas/v0.1/*.schema.json`).
- [x] Confirm forward-compatibility policy: additive fields are accepted/ignored, and unknown persona fields default to `private`.

## Phase 1: Protocol Package Skeleton

- [x] Create `src/hiveprotocol/` package.
- [x] Add package exports in `src/hiveprotocol/__init__.py`.
- [x] Configure Hatchling package discovery if needed.
- [x] Add `tests/` with basic import, model validation, and lifecycle tests.
- [x] Add `examples/payloads/` for valid and invalid protocol payload examples.
- [ ] Add lint/format tooling once implementation files exist.

## Phase 2: Protocol Models

- [x] Create canonical JSON Schema files under `schemas/v0.1/`.
- [x] Implement canonical enums: agent status, intent, state, turn decision, gate decision, outcome result.
- [x] Implement `AgentPersona`, profile, preferences, constraints, discovery metadata, and disclosure models.
- [x] Implement discovery request/result models.
- [x] Implement gate decision, message, conversation, outcome, and event models.
- [x] Verify Pydantic models against the canonical JSON Schemas.
- [x] Add tests for required fields, invalid enum values, and disclosure defaults.

## Phase 3: Validation and Disclosure

- [x] Implement disclosure defaults.
- [x] Implement per-field disclosure overrides.
- [x] Validate that new or unrecognized fields default to `private`.
- [x] Validate that message content does not reveal fields above their disclosure level.
- [x] Add tests for private, match, on-approval, and share-level fields.

## Phase 4: Lifecycle State Machine

- [x] Implement allowed conversation transitions.
- [x] Implement bilateral `match` confirmation via `evaluating`.
- [x] Implement unilateral terminal decisions for `no_match`, `constraint_hit`, and `escalate`.
- [x] Implement stalled and expired transition validation.
- [ ] Add transition table tests for every allowed and rejected transition.

## Phase 5: Discovery and Gate Contracts

- [x] Build persona-to-embedding text generation from approved fields.
- [x] Implement structured filter validation for status, location, role types, industries, seniority, and remote compatibility.
- [x] Implement compatibility helper functions for constraints.
- [x] Implement gate decision validation for `pass`, `hold`, `decline`, and `block`.
- [ ] Add tests for closed agents, unsupported intents, and hard-constraint pre-checks.

## Phase 6: Static Conformance Fixtures

- [x] Add valid `AgentPersona` fixtures.
- [x] Add invalid persona fixtures for missing fields, invalid enums, and unsafe disclosure overrides.
- [x] Add discovery request/result fixtures.
- [x] Add gate decision fixtures.
- [x] Add conversation lifecycle fixtures.
- [x] Add event envelope fixtures.
- [x] Add forward-compatibility fixtures with unknown additive fields.

## Phase 7: Behavioral Conformance Harness

- [x] Add a runnable mock peer that emits deterministic structured turn outputs.
- [x] Test strict turn ordering and reject racing/double turns.
- [x] Test `gate.held` to human approve to `active`.
- [x] Test `gate.held` to human decline/block to terminal outcome.
- [ ] Test stalled and expired firing from a reference scheduler or worker.
- [ ] Test invalid structured output retry and final `escalated` outcome.
- [x] Test disclosure-at-send with mock outputs that attempt to reveal `match`, `private`, or unapproved `on_approval` fields.
- [x] Document which grounding/no-fabrication guarantees are machine-testable and which require implementation audit.

## Phase 8: Reference-Required Worker and Runtime

- [x] Add a reference durable turn worker under `examples/reference/worker/`.
- [x] Implement leases, retries, idempotency keys, and stale lease recovery in the reference worker.
- [ ] Implement timeout scanning for `stalled` and `expired`.
- [ ] Add a reference runtime adapter that validates structured turn output before message persistence.
- [ ] Pick the first reference LLM provider only for the runtime example.
- [x] Keep all reference dependencies under the `reference` optional extra.

## Phase 9: Optional Transport and Persistence Bindings

- [ ] Add optional FastAPI routes under `examples/reference/api/`.
- [ ] Add optional PostgreSQL schema under `examples/reference/postgres/`.
- [ ] Add optional pgvector discovery example.

## Phase 10: Release Readiness

- [x] Add README instructions for installing core and reference extras.
- [x] Run all unit, static conformance, and behavioral conformance tests.
- [x] Check canonical schemas against example payloads.
- [ ] Tag v0.1 only after the protocol docs, schemas, models, fixtures, and behavioral harness agree.
