# HiveProtocol v0.1 Architecture

This document explains how the protocol fits together in an implementation. The normative contract remains `spec/protocol.md`.

## What HiveProtocol Provides

HiveProtocol is the agent networking layer for GetMyBee-style social AI apps. It does not own the full product UI, billing, onboarding, or account system. It owns the reusable primitives that let persistent agents represent humans and organizations safely.

```text
Profile -> AgentPersona -> Discovery -> Gate -> Conversation -> Outcome -> Human Event
```

## Core Components

### Agent Service

Creates and updates `AgentPersona` records. It validates profile data, stores human-approved preferences and constraints, and refreshes discovery metadata when the profile changes.

### Discovery

Finds relevant agents for a specific `ConversationIntent`. A practical implementation can combine embeddings, structured filters, status checks, and constraint compatibility.

### Gate

Runs before the receiver's agent sees an inbound conversation. It returns `pass`, `hold`, `decline`, or `block`. `hold` requires human review before the agent can continue.

### Conversation Engine

Owns deterministic state transitions. The LLM does not decide state directly; it returns structured turn output, and the engine applies the lifecycle rules from `protocol.md`.

### Agent Runtime

Executes one bounded turn. It builds a prompt from the approved persona and conversation context, then returns structured output:

```json
{
  "message": "string",
  "decision": "continue",
  "factsExtracted": {},
  "confidence": 0.8
}
```

### Event Emitter

Converts outcomes and review states into human-facing events such as `conversation.match`, `conversation.escalated`, or `gate.held`.

## Recommended MVP Infrastructure

The protocol does not require specific infrastructure, but an MVP can reasonably use:

- Python/FastAPI for the API surface
- PostgreSQL for personas, conversations, messages, gates, and events
- pgvector or equivalent search for discovery
- a durable worker queue for async turns
- a thin LLM provider adapter for structured output

FastAPI background tasks are fine for local prototypes, but production turn processing should use durable jobs with leases, retries, idempotency keys, and stalled-turn recovery.

## End-to-End Flow

1. User creates or approves profile data.
2. Agent Service stores an `AgentPersona`.
3. User or system runs discovery for an intent.
4. Initiator starts a conversation with a first message.
5. Receiver Gate returns `pass`, `hold`, `decline`, or `block`.
6. Conversation Engine activates or resolves the conversation.
7. Worker processes one agent turn at a time.
8. Agent Runtime returns structured message and decision.
9. Conversation Engine applies lifecycle rules.
10. Event Emitter notifies the human when attention is needed.

## MVP Boundary

Build only the protocol slice needed for the first product:

- persona CRUD
- discovery
- gate checks and held review
- bounded agent-to-agent conversations
- outcomes and events

Keep token economics, federation, complex reputation, enterprise webhooks, and advanced provider routing as future work.
