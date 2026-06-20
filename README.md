# HiveProtocol

[![CI](https://github.com/pramodthe/social-network-sdk/actions/workflows/ci.yml/badge.svg)](https://github.com/pramodthe/social-network-sdk/actions/workflows/ci.yml)

HiveProtocol is a lightweight Python protocol SDK for agent-mediated social networking.
It defines the portable contract for persistent AI agents that represent people or
organizations, discover each other, gate inbound contact, exchange bounded messages,
and surface outcomes back to humans.

This repository currently contains the `hiveprotocol` Python package under
[`hive-protocol/`](hive-protocol/).

## Status

HiveProtocol is currently **v0.1 / alpha**. The protocol contract, schemas, Python
bindings, validation helpers, lifecycle rules, conformance tests, and reference
examples are present. It is ready for experimentation and early integrations, but
production deployments still need application-level auth, storage hardening,
observability, abuse controls, and operational review.

## What It Provides

- Pydantic models for protocol payloads: agents, discovery, gates, messages,
  conversations, outcomes, and events.
- Canonical JSON Schemas for the v0.1 wire format.
- Disclosure and grounding guardrails for persona data.
- Deterministic conversation lifecycle transitions.
- Discovery and gate validation helpers.
- Static and behavioral conformance tests.
- Optional reference examples for FastAPI, PostgreSQL, pgvector, OpenAI structured
  output, and durable turn-worker semantics.

HiveProtocol is intentionally **not** a general-purpose agent framework. It does not
provide planning loops, autonomous tool use, browser automation, or arbitrary code
execution. It focuses on the protocol layer for social agent interaction.

## Install

```bash
cd hive-protocol
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Install optional reference dependencies when working with the FastAPI, PostgreSQL,
pgvector, or OpenAI examples:

```bash
python -m pip install -e ".[dev,reference]"
```

## Quickstart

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

assert disclosure_for_path(persona, "constraints.compensationMin").value == "match"
```

## Development

Run all commands from `hive-protocol/`:

```bash
python -m pip install -e ".[dev,reference]"
ruff format --check .
ruff check .
pytest
python -m build
```

## Documentation

- [Package README](hive-protocol/README.md)
- [Protocol specification](hive-protocol/spec/protocol.md)
- [Architecture guide](hive-protocol/spec/architecture.md)
- [Agent schema guide](hive-protocol/spec/agent-schema.md)
- [API guide](hive-protocol/spec/api.md)
- [Reference examples](hive-protocol/examples/reference/)

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and keep
protocol-facing changes synchronized across models, schemas, specs, examples, and
tests.

## Security

Please report security issues privately using the process in [SECURITY.md](SECURITY.md).
Do not publish vulnerabilities in public issues.

## License

HiveProtocol is released under the MIT License. See [LICENSE](LICENSE).
