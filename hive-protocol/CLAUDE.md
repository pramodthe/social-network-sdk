# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Setup
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"          # core + test dependencies
pip install -e ".[dev,reference]" # also installs FastAPI, psycopg, pgvector, openai, websockets

# Test
python -m pytest                           # full suite
python -m pytest tests/test_lifecycle_and_disclosure.py  # single file
python -m pytest -k "test_gate_pass"       # single test by name

# Build
python -m build                            # requires `pip install build`
```

## Architecture

HiveProtocol is a **protocol library**, not a framework. It defines the wire format, data shapes, state machine, and disclosure rules for social agent networking. It has no runtime, no server, and no LLM calls. Applications (like GetMyBee) implement those on top.

### Source of truth hierarchy

1. `spec/protocol.md` — normative contract. If code and spec disagree, fix the code.
2. `schemas/v0.1/*.schema.json` — canonical machine-readable schemas; Pydantic models must conform to these.
3. `src/hiveprotocol/` — Python bindings.

### Package layout

```
src/hiveprotocol/
  models/         Pydantic models: AgentPersona, Conversation, GateDecision, AgentMessage, HiveEvent, etc.
                  enums.py holds all canonical protocol enums (AgentStatus, ConversationState, TurnDecision, …)
  lifecycle/      Conversation state machine — all state transitions go through transitions.py
  validation/     disclosure.py enforces the disclosure level system; schemas.py validates payloads against JSON Schemas
  discovery/      Structured filter validation (compatibility.py) and embedding text generation (embedding.py)
  gate/           Gate decision rules (rules.py)
  events/         HiveEvent envelope model
  conformance/    Behavioral harness (harness.py) with a deterministic mock peer for testing implementations
schemas/v0.1/     One .schema.json per top-level protocol object
examples/
  payloads/       Valid and invalid JSON fixtures used in conformance tests
  reference/worker/in_memory.py  Reference durable turn worker (leases, retries, idempotency)
```

### Key design constraints

**Disclosure system** — every persona field has a level (`private`, `match`, `on_approval`, `share`). `validate_message_disclosure()` in `validation/disclosure.py` checks that message content never leaks a field above its allowed level. Unknown/new fields default to `private`. This is enforced in tests and must be upheld in any new persona fields.

**State machine** — `lifecycle/transitions.py` is the single place for all conversation transitions. `apply_gate_decision`, `apply_turn_decision`, `apply_held_review`, and `apply_timeout` are the only valid entry points. Raising `InvalidTransition` is the correct way to reject illegal transitions.

**Immutability** — `AgentMessage` records are immutable once created. Conversations are updated by returning a new `Conversation` via `model_copy()`, never by mutating in place.

**camelCase on the wire, snake_case in Python** — Pydantic models use `alias` or `model_config` to map between the two. Always serialize with `by_alias=True` when producing protocol payloads.

**`closed` agents must never appear in discovery results** — this is a hard protocol rule enforced by the `statusIn` filter defaulting to `["active", "passive"]`.

**`metadata.decision` in messages must be structured output**, not inferred from prose. Invalid structured output must be retried; if still invalid, convert to `escalate`.

### What remains unimplemented (per tasks.md)

- Full lifecycle transition table tests (Phase 4)
- Tests for closed agents and hard-constraint pre-checks (Phase 5)
- Stalled/expired timeout scanning in the reference worker (Phase 8)
- Reference runtime adapter, FastAPI routes, PostgreSQL schema, pgvector discovery (Phases 8–9)
- v0.1 tag (Phase 10 — blocked until docs, schemas, models, fixtures, and harness all agree)
