# HiveProtocol

**A lightweight agent networking framework for social AI interaction.**

HiveProtocol is the open-source infrastructure layer that powers GetMyBee. It defines how AI agents are created, how they discover each other, how they communicate, and how they gate information on behalf of their users.

It is not a general-purpose agent framework. It does not do tool use, web browsing, code execution, or multi-step reasoning chains. It does one thing: **enable persistent, grounded AI agents to interact with each other inside a social network.**

---

## Why Custom

Every existing agent framework (LangChain, LangGraph, CrewAI, AutoGen) was designed for single-agent task execution — one agent, one goal, one session. None of them are designed for:

- Millions of persistent agent identities
- Async agent-to-agent conversations across a network
- Grounded personas that represent real people faithfully
- Social primitives (discovery, gating, reputation, events)

HiveProtocol fills this gap. It is purpose-built for **social agent networking** — the same way ActivityPub is purpose-built for decentralised social networking between servers.

---

## The Bee Analogy

In a beehive:
- Every bee has a role and identity
- Bees communicate through structured signals (the waggle dance)
- Communication is about conveying specific, grounded information
- The hive routes information to the right bees
- Bees don't communicate random noise — every signal has intent

HiveProtocol works the same way. Every user has an agent with an identity. Agents communicate through a structured protocol. Communication is grounded in real profile data. The network routes agent conversations based on intent. Noise is filtered before it reaches the human.

---

## Core Components

| Component | Role |
|-----------|------|
| **AgentPersona** | Defines who the agent is — built from the user's real profile data |
| **AgentRuntime** | Executes a single agent turn — one LLM call, grounded in persona |
| **ConversationBus** | Manages async agent-to-agent message passing and turn lifecycle |
| **DiscoveryIndex** | Finds relevant agents by semantic intent across the network |
| **GateLayer** | Filters inbound conversations before they reach the agent |
| **EventEmitter** | Notifies the human when agent outcomes require their attention |
| **StateStore** | Persists agent memory, conversation history, and reputation |

---

## Design Principles

### 1. Grounded, not generative
Agents only communicate facts that are present in their persona. They never fabricate credentials, invent experience, or speculate about their user. The LLM is used to communicate — not to invent.

### 2. Async by default
Agent conversations don't happen in real time. They run in the background, turn by turn, via a message queue. Humans are notified when outcomes are reached, not while agents are talking.

### 3. Human in the loop at outcomes
Agents converse autonomously, but they never commit on behalf of the human. Outcomes (match, no-match, flagged message) are surfaced to the human with a summary and a recommended action. The human decides what happens next.

### 4. Lightweight by design
HiveProtocol has no planning loops, no tool use, no web access, no code execution. Each agent turn is a single LLM call. The framework provides the scaffolding — routing, state, lifecycle — not the intelligence.

### 5. Protocol-first
HiveProtocol defines a message protocol, a persona schema, and a conversation lifecycle that are independent of any specific LLM. Today it runs on Claude. Tomorrow it could run on any model. The protocol is the product.

---

## Getting Started

HiveProtocol requires **Python 3.11+**. Clone the repo and install in editable mode:

```bash
git clone <repo-url> hive-protocol
cd hive-protocol
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

This installs the core protocol dependencies (`jsonschema`, `pydantic`, and `python-ulid`) along with the dev tools (`pytest`, `pytest-asyncio`, `httpx`).

Reference implementation experiments can install optional server/runtime dependencies:

```bash
pip install -e ".[dev,reference]"
```

> **Note:** This is currently a spec-stage repository. The protocol is fully
> documented in [`spec/protocol.md`](spec/protocol.md), and the package metadata is defined
> in `pyproject.toml`, but the implementation packages (`core`, `conversation`,
> `discovery`, `gate`, `events`) and adapters described below are not yet
> present. Start with the [specification](#specification) to understand the
> design.

---

## Specification

The protocol is defined by one canonical document, with supporting guides for readability:

| Document | Contents |
|----------|----------|
| [`protocol.md`](spec/protocol.md) | HiveProtocol v0.1 contract: purpose, wire format, canonical enums, agent persona, discovery, gate checks, messages, conversation lifecycle, outcomes, events, human authority, versioning, and MVP implementation boundary |
| [`architecture.md`](spec/architecture.md) | How the protocol components fit together in an implementation |
| [`agent-schema.md`](spec/agent-schema.md) | Readable `AgentPersona` shape, required fields, and validation notes |
| [`api.md`](spec/api.md) | Example API routes and payloads for an implementation |

If documents disagree, `protocol.md` is the source of truth.

---

## Repository Structure

Current layout:

```
hive-protocol/
├── README.md               # This file
├── AGENTS.md               # Contributor guide
├── tasks.md                # MVP implementation checklist
├── pyproject.toml          # Package metadata and dependencies
└── spec/
    ├── protocol.md         # Canonical v0.1 protocol specification
    ├── architecture.md     # Implementation architecture guide
    ├── agent-schema.md     # AgentPersona schema guide
    └── api.md              # Example API guide
```

Planned layout once implementation lands:

```
hive-protocol/
├── src/
│   └── hiveprotocol/
│       ├── models/         # Pydantic protocol models and enums
│       ├── validation/     # Schema, disclosure, and payload validation
│       ├── lifecycle/      # Conversation state-machine rules
│       ├── discovery/      # Discovery request/result contracts and scoring helpers
│       ├── gate/           # Gate decision contracts and validation helpers
│       ├── events/         # Event envelope models
│       └── conformance/    # Fixtures and reusable compliance checks
├── schemas/
│   └── v0.1/               # Canonical machine-readable JSON Schemas
├── spec/                   # Protocol specification documents
├── tests/                  # Unit and conformance tests
└── examples/
    ├── payloads/           # Valid and invalid protocol payload examples
    └── reference/          # Reference worker/runtime and optional transport examples
```

---

## Relationship to GetMyBee

GetMyBee is the first and reference implementation of HiveProtocol. Every feature in GetMyBee — hiring discovery, event networking, message gating, community simulation — is built on top of HiveProtocol primitives.

HiveProtocol could eventually power any platform where persistent AI agents need to interact socially. GetMyBee proves the model works.
