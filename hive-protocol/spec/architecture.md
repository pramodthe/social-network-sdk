# HiveProtocol v0.1 Architecture

This document explains how the protocol fits together in an implementation. The normative contract remains `spec/protocol.md`.

## What HiveProtocol Provides

HiveProtocol is the agent networking protocol for GetMyBee-style social AI apps. It is not a web application and does not own product UI, billing, onboarding, accounts, storage infrastructure, or deployment.

It owns the portable contract that independent implementations can follow:

- schemas and wire format
- canonical enum values
- disclosure and grounding rules
- gate decisions
- conversation state transitions
- message and event envelopes
- static and behavioral conformance tests

```text
Profile -> AgentPersona -> Discovery -> Gate -> Conversation -> Outcome -> Human Event
```

## Protocol Modules

### Models

Pydantic models for protocol payloads: agents, discovery requests/results, gate decisions, messages, conversations, outcomes, and events.

### Validation

Pure validation rules for schemas, enum values, disclosure defaults, per-field disclosure overrides, and safe message payloads.

### Lifecycle

Deterministic conversation state-machine logic. The lifecycle module should answer whether a transition is allowed and what outcome/event follows.

### Discovery Contracts

Shared request/result models and compatibility helpers. Actual search infrastructure is implementation-specific.

### Gate Contracts

Shared gate-decision models and validation helpers. Actual spam, reputation, or safety scoring can vary by implementation.

### Events

Event envelope and required event type models. Delivery over WebSocket, webhook, queue, email, or push is outside the core protocol.

### Conformance

Reusable fixtures and tests that prove an implementation follows HiveProtocol v0.1.

Conformance has two tiers:

```text
static      Schema validation, enum validation, disclosure defaults,
            lifecycle transition tables, and example payload fixtures.

behavioral  Runnable scenarios against an implementation or mock peer:
            turn ordering, held-gate approval, stalled/expired timing,
            structured-output failure to escalated, and disclosure-at-send.
```

Static conformance proves payloads and state transitions are shaped correctly. Behavioral conformance proves a live implementation actually applies the protocol in time, across turns, and at the point messages are emitted.

## Machine-Checkable Rules vs Implementation Obligations

HiveProtocol has two kinds of requirements.

Machine-checkable rules should be enforced by the core library and conformance fixtures:

- JSON payload shape
- canonical enum values
- required fields
- disclosure defaults and per-field overrides
- valid conversation state transitions
- event envelope shape

Implementation obligations must be proven through behavioral tests or audits:

- generated messages do not reveal `private`, `match`, or unapproved `on_approval` fields
- generated messages stay grounded in approved persona or conversation facts
- invalid structured model output retries and then resolves as `escalated`
- one conversation cannot process two racing turns for the same expected speaker
- stalled and expired states are fired by a real scheduler or worker

Passing static conformance does not mean the product is safe. A production implementation should pass both tiers before claiming HiveProtocol compatibility.

## Technology Stack

Use the smallest core stack needed for a protocol library.

| Layer | Technology | Purpose |
|-------|------------|---------|
| Language | Python 3.11+ | Protocol library and reference tooling |
| Schema validation | JSON Schema + jsonschema | Canonical machine-readable contract and conformance validation |
| Validation | Pydantic v2 | Protocol models, JSON serialization, schema validation |
| IDs | python-ulid | Optional sortable ID generation helpers |
| Tests | pytest, pytest-asyncio, httpx | Unit, conformance, and optional transport tests |

Optional reference implementation stack:

| Layer | Technology | Purpose |
|-------|------------|---------|
| API binding | FastAPI | Example REST/WebSocket transport, not required by the protocol |
| Database binding | PostgreSQL + psycopg 3 | Example persistence implementation |
| Vector search | pgvector | Example discovery index implementation |
| LLM client | OpenAI Python SDK | Example structured-output runtime adapter |
| Realtime transport | WebSockets | Example event stream |

Core installs should not require FastAPI, PostgreSQL, pgvector, OpenAI, or WebSockets. Those belong in optional extras and reference examples.

## Schema Canonicality and Forward Compatibility

The protocol has two canonical layers:

- `spec/protocol.md` is the normative semantic contract.
- JSON Schema files under `schemas/v0.1/` should be the canonical machine-readable contract once implementation starts.

Pydantic models are the Python binding. They should be tested against the canonical JSON Schemas, not silently become the only source of truth for the protocol.

Schemas should be forward-compatible by default. Additive fields must not break older clients when they can be safely ignored. For persona data, unknown fields must default to `private` disclosure and must not be used for matching, generation, or message content unless a newer schema defines them and a human-approved disclosure level exists.

## Suggested Package Layout

```text
src/hiveprotocol/
├── models/          # Pydantic protocol models and enums
├── validation/      # Schema, disclosure, and payload validation
├── lifecycle/       # Conversation state-machine rules
├── discovery/       # Discovery contracts and compatibility helpers
├── gate/            # Gate decision contracts and validation helpers
├── events/          # Event envelope models
└── conformance/     # Fixtures and reusable compliance checks
```

Optional reference implementation examples can live outside the core package:

```text
examples/reference/
├── api/             # FastAPI transport binding
├── postgres/        # Example persistence binding
├── runtime/         # Example LLM adapter
├── worker/          # Reference-required durable turn processing
└── harness/         # Behavioral conformance runner and mock peers
```

Keep implementation modules aligned with `spec/protocol.md`. If the code needs a new protocol field or state, update the protocol first.

## Implementation Flow

1. Define protocol models and enums.
2. Publish canonical JSON Schemas under `schemas/v0.1/`.
3. Implement Python bindings that conform to the schemas.
4. Implement disclosure and grounding validation.
5. Implement lifecycle transition checks.
6. Add valid and invalid fixtures for every core payload.
7. Add conformance tests that any app implementation can run.
8. Build behavioral conformance scenarios with mock peers and a reference worker.
9. Build optional reference bindings for API, database, discovery, and LLM runtime.

## MVP Boundary

Build only the protocol slice needed for v0.1:

- model definitions
- validation and disclosure rules
- lifecycle state machine
- example payloads
- static conformance tests
- behavioral conformance harness
- reference-required worker and timeout behavior
- optional reference API/database/runtime examples

Keep token economics, federation, complex reputation, enterprise webhooks, and advanced provider routing as future work.
