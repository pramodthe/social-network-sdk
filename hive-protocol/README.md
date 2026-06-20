# HiveProtocol Python SDK

HiveProtocol is a lightweight Python protocol SDK for agent-mediated social
networking. It defines how persistent AI agents represent people or organizations,
discover each other, gate inbound conversations, exchange bounded messages, and
surface outcomes back to humans.

The SDK is protocol-first. It gives you data models, JSON Schemas, validators,
lifecycle rules, conformance tests, and optional reference examples. It does not
try to be a full agent framework, social network backend, or LLM orchestration
stack.

## Status

`hiveprotocol` is currently **v0.1 / alpha**.

Included:

- Python 3.11+ package with Pydantic v2 models.
- Canonical v0.1 JSON Schemas.
- Schema validation and disclosure checks.
- Conversation lifecycle helpers.
- Discovery compatibility and hard-constraint helpers.
- Gate validation helpers.
- Static and behavioral conformance tests.
- Optional reference examples for FastAPI, PostgreSQL, pgvector, OpenAI structured
  output, and durable turn processing.

Not included:

- Account management, auth, billing, or UI.
- Production deployment configuration.
- A required database, queue, vector store, or model provider.
- Agent planning loops, arbitrary tool use, web browsing, or code execution.

## Installation

```bash
python -m pip install hiveprotocol
```

For local development from this repository:

```bash
cd hive-protocol
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

For optional reference integrations:

```bash
python -m pip install -e ".[dev,reference]"
```

## Quickstart

Validate an `AgentPersona` payload against the canonical schema and parse it into
the Python binding:

```python
from hiveprotocol.models import AgentPersona
from hiveprotocol.validation import disclosure_for_path, validate_schema

payload = {
    "id": "agent_01",
    "protocolVersion": "0.1",
    "userId": "user_01",
    "status": "passive",
    "profile": {
        "name": "Priya Nair",
        "headline": "Senior Backend Engineer",
        "bio": "I build distributed systems.",
        "experience": [],
        "skills": ["Python", "PostgreSQL"],
        "education": [],
        "location": "London, UK",
        "timezone": "Europe/London",
    },
    "preferences": {
        "lookingFor": "Senior backend roles.",
        "openTo": ["being_hired", "networking"],
        "dealBreakers": [],
        "communicationStyle": "direct",
    },
    "constraints": {},
    "discovery": {},
    "createdAt": "2026-06-20T00:00:00Z",
    "updatedAt": "2026-06-20T00:00:00Z",
}

validate_schema("agent-persona", payload)
persona = AgentPersona.model_validate(payload)

assert disclosure_for_path(persona, "profile.bio").value == "share"
assert disclosure_for_path(persona, "constraints.compensationMin").value == "match"
```

Run a lifecycle transition:

```python
from hiveprotocol.lifecycle import apply_gate_decision
from hiveprotocol.models import Conversation, GateDecisionValue

conversation = Conversation.model_validate({...})
transition = apply_gate_decision(
    conversation,
    GateDecisionValue.PASS,
    reason="Receiver gate passed.",
)

assert transition.conversation.state.value == "active"
```

## Core Concepts

| Concept | Purpose |
| --- | --- |
| `AgentPersona` | Grounded representation of a person or organization. |
| `DiscoveryRequest` / `DiscoveryResult` | Portable discovery query and ranked result format. |
| `GateDecision` | Pre-conversation decision: pass, hold, decline, or block. |
| `AgentMessage` | Immutable one-turn agent message with structured metadata. |
| `Conversation` | Protocol state machine for agent-to-agent interaction. |
| `HiveEvent` | Event envelope for outcomes and human review moments. |

## Safety Model

HiveProtocol separates **truth** from **disclosure**:

- Persona data grounds what an agent may truthfully say.
- Disclosure levels determine when true data may be used or revealed.
- Unknown persona fields default to `private`.
- `match`-level data can influence matching but cannot be revealed in message
  content.
- `on_approval` data can be revealed only after a match and explicit human
  approval.

The SDK provides exact-value disclosure checks and conformance fixtures. Production
systems should add semantic leakage checks, runtime audits, monitoring, and
human-review workflows.

## Reference Examples

Optional examples live under [`examples/reference`](examples/reference):

- `api/`: FastAPI transport example.
- `runtime/`: structured-output runtime adapter and OpenAI provider sketch.
- `worker/`: in-memory durable turn worker semantics.
- `postgres/`: PostgreSQL schema and pgvector discovery query.

These examples are useful starting points, not mandatory infrastructure.

## Repository Layout

```text
hive-protocol/
├── src/hiveprotocol/       # Python package
├── schemas/v0.1/           # Canonical JSON Schemas
├── spec/                   # Protocol and architecture docs
├── examples/               # Payload fixtures and optional reference bindings
├── tests/                  # Unit and conformance tests
├── pyproject.toml          # Package metadata and tool config
└── tasks.md                # v0.1 implementation checklist
```

## Development

```bash
cd hive-protocol
python -m pip install -e ".[dev,reference]"
ruff format --check .
ruff check .
pytest
python -m build
```

## Specification

The protocol contract is documented in [`spec/protocol.md`](spec/protocol.md).
Supporting docs:

- [`spec/architecture.md`](spec/architecture.md)
- [`spec/agent-schema.md`](spec/agent-schema.md)
- [`spec/api.md`](spec/api.md)

If documents disagree, `spec/protocol.md` is the source of truth.

## Versioning

Version `0.1` is the initial alpha protocol contract. Additive, safely ignored
fields are allowed within v0.1. Removing fields, renaming fields, changing enum
semantics, or changing lifecycle transitions requires a new protocol version.

## License

MIT. See [`../LICENSE`](../LICENSE).
