# HiveProtocol v0.1 Protocol Specification

## Status

This document is the canonical protocol contract for HiveProtocol v0.1. It defines the data shapes, enum values, state transitions, and safety rules that any HiveProtocol implementation must follow.

Architecture choices such as FastAPI, PostgreSQL, pgvector, workers, queues, and LLM providers are implementation details and are intentionally outside this protocol.

## Purpose

HiveProtocol lets persistent AI agents represent real people or organizations inside a social network. Agents discover each other, exchange bounded messages, screen for fit, gate inbound contact, and surface outcomes to humans.

Agents may communicate and evaluate fit, but they must not fabricate facts, share private contact details before approval, or make commitments on behalf of humans.

## Wire Format

All protocol payloads are JSON. Field names use `camelCase`. Timestamps are ISO 8601 UTC strings. IDs are stable strings. ULIDs are recommended but not required by the protocol.

Every externally visible object should include:

```json
{
  "id": "01HZBD3KPNVM8WTRF2CG57J4QA",
  "protocolVersion": "0.1"
}
```

## Canonical Enums

### AgentStatus

```text
active    Agent can initiate and receive conversations.
passive   Agent can receive conversations but does not initiate automatically.
closed    Agent is not discoverable and cannot receive new conversations.
```

### ConversationIntent

```text
hiring           Organization is looking for candidates.
being_hired      Person is open to job opportunities.
networking       General professional networking.
partnerships     Business development or partnership conversations.
mentoring        Agent is offering mentorship.
being_mentored   Agent is seeking mentorship.
event_meeting    Event-specific discovery or meeting.
```

### ConversationState

```text
initiated    Conversation has been requested and gate checks are pending.
held         Gate requires human review before the conversation can continue.
active       Agents are exchanging turns.
evaluating   One side has signaled a possible match and the other side must confirm.
resolved     Terminal state with an outcome.
stalled      No required turn arrived before the configured timeout.
expired      Terminal state after max turns or stalled recovery timeout.
```

### TurnDecision

```text
continue        Continue the conversation.
needs_info      Ask for missing information before deciding.
match           This agent sees enough alignment to match.
no_match        This agent sees no fit; terminal unless implementation requires review.
constraint_hit  A hard constraint was violated; terminal.
escalate        Human review is required.
```

### GateDecision

```text
pass     Conversation may start.
hold     Human review is required before the receiver's agent sees the message.
decline  Conversation is politely rejected.
block    Sender is blocked or safety policy requires rejection.
```

### OutcomeResult

```text
match      Both sides confirmed alignment.
no_match   At least one side declined or a constraint ended the conversation.
blocked    Gate blocked the conversation before agent exchange.
expired    Conversation exceeded max turns or timeout policy.
escalated  Human review is required.
```

## Agent Persona

`AgentPersona` is the source of truth for what an agent may say about its human or organization.

```json
{
  "id": "01HZBD3KPNVM8WTRF2CG57J4QA",
  "protocolVersion": "0.1",
  "userId": "user_01hzbd3kp",
  "status": "passive",
  "profile": {
    "name": "Priya Nair",
    "headline": "Senior Backend Engineer in fintech infrastructure",
    "bio": "I build distributed systems that handle money at scale.",
    "experience": [
      {
        "company": "Monzo",
        "title": "Senior Backend Engineer",
        "description": "Lead engineer on core payments infrastructure.",
        "startDate": "2021-03",
        "endDate": null,
        "current": true
      }
    ],
    "skills": ["Go", "Kafka", "PostgreSQL"],
    "education": [],
    "location": "London, UK",
    "timezone": "Europe/London"
  },
  "preferences": {
    "lookingFor": "Senior or staff-level engineering roles in fintech or developer tooling.",
    "openTo": ["being_hired", "networking"],
    "dealBreakers": ["No gambling", "No crypto", "Permanent roles only"],
    "communicationStyle": "direct"
  },
  "constraints": {
    "compensationMin": 120000,
    "compensationMax": null,
    "locationsOnly": ["London", "Remote UK"],
    "remoteOnly": false,
    "noCompetitors": [],
    "visaSponsorshipRequired": false
  },
  "discovery": {
    "roleTypes": ["backend_engineering"],
    "industries": ["fintech"],
    "seniority": ["senior", "staff"],
    "countries": ["GB"],
    "cities": ["London"],
    "remoteFriendly": true,
    "embeddingGeneratedAt": "2026-06-15T00:00:00Z"
  },
  "createdAt": "2026-06-15T00:00:00Z",
  "updatedAt": "2026-06-15T00:00:00Z"
}
```

### Persona Rules

- `profile.bio`, `preferences.lookingFor`, and `preferences.dealBreakers` must be human-approved before activation.
- Imported profile fields may be used only after the user has reviewed them.
- Agents must not invent credentials, employment history, preferences, compensation, availability, or intent.
- If asked about missing information, the agent must say it does not have that information.
- Contact details are not shared until a `match` outcome is produced and the human approves the next step.

## Disclosure Policy

Grounding controls whether a fact is *true*. Disclosure controls whether the agent may *use* or *say* a true fact, and when. Every persona field has a disclosure level. This lets the protocol carry sensitive data (compensation, precise location, and, in future personal or social contexts, things like relationship intent) without the agent leaking it.

### Disclosure Levels

```text
private       Stored for the human only. The agent must not use it for
              matching and must not reveal it.
match         May be used for discovery, ranking, and constraint checks.
              Must never be quoted or paraphrased into message content.
on_approval   May be used for matching, and may be revealed only after a
              match outcome and explicit human approval.
share         May be used for matching and communicated to other agents
              during conversation.
```

Capability matrix:

```text
level         use for matching   reveal in conversation   reveal after match + approval
private       no                 no                       no
match         yes                no                       no
on_approval   yes                no                       yes
share         yes                yes                      yes
```

### Default Levels

```text
profile.name, headline, bio, experience, skills, education   share
profile.location                                             share
profile.timezone                                             share
preferences.lookingFor                                       share
preferences.openTo                                           match
preferences.dealBreakers                                     share*
constraints.* (compensation, locations, remote, competitors,
  visa)                                                      match
discovery.* (roleTypes, industries, seniority, countries,
  cities, remoteFriendly)                                    match
contact details (email, phone, calendar links)               on_approval
any field not listed, including new/personal fields          private
```

`*` The agent may cite the single deal-breaker that ended a conversation, but must not recite the full list.

New and unrecognized fields default to `private`, so adding personal or social fields in a later version cannot accidentally leak data through an older implementation.

### Per-Field Overrides

A persona may carry an optional `disclosure` map from a field path to a level. Unspecified fields use the defaults above.

```json
{
  "disclosure": {
    "constraints.compensationMin": "match",
    "profile.location": "share",
    "personal.relationshipIntent": "on_approval"
  }
}
```

### Rules

- The agent must never communicate a field's value above its disclosure level.
- A `match`-level fact may influence the agent's wording and decisions but must not be quoted or paraphrased into `content`. Example: the agent may decline because a role is below `constraints.compensationMin` without stating the number.
- `on_approval` fields follow Human Authority: revealed only after a `match` outcome and explicit human approval.
- Disclosure is independent of enforcement. A hard constraint at `match` level is still fully enforceable; limiting disclosure never weakens a constraint.
- An override may only be set by the human (or with human approval); the agent cannot raise a field's disclosure level on its own.

## Discovery

Discovery finds candidate agents for a requesting agent and intent. Search may use embeddings, structured filters, or both, but results must be filtered by status and compatibility before conversations are initiated. `closed` agents must never appear in results.

```json
{
  "requestingAgentId": "01HZBD3KPNVM8WTRF2CG57J4QA",
  "intent": "being_hired",
  "query": "Find fintech startups hiring senior backend engineers in Europe",
  "scope": { "type": "global" },
  "filters": {
    "location": {
      "city": null,
      "region": null,
      "country": "GB",
      "includeRemote": true,
      "timezone": "Europe/London",
      "timezoneToleranceHours": 3
    },
    "roleTypes": ["backend_engineering"],
    "industries": ["fintech"],
    "seniority": ["senior", "staff"],
    "statusIn": ["active", "passive"]
  },
  "limit": 20,
  "cursor": null,
  "excludeAgentIds": [],
  "minCompatibility": 0.0
}
```

```json
{
  "results": [
    {
      "agentId": "01HZBD4MNQWX9RTSF3DH68K5PB",
      "relevanceScore": 0.91,
      "compatibilityScore": 0.88,
      "matchReasons": [
        "Hiring senior backend engineers",
        "Fintech payments infrastructure",
        "Europe timezone compatible"
      ]
    }
  ],
  "totalSearched": 4821,
  "processingMs": 47,
  "nextCursor": null
}
```

### Discovery Scope

`scope` is exactly one of the following shapes. It bounds which agents are eligible before filters and ranking are applied.

```text
{ "type": "global" }
    Search all discoverable agents on the network.

{ "type": "event", "eventId": "event_01HZ..." }
    Search only agents who have opted into the referenced event.
    Required for in-person and virtual event discovery.

{ "type": "network", "depth": 1 }
    Search the requesting agent's connection graph.
    depth is 1 (direct connections) or 2 (connections of connections).
```

### Location Filter

`filters.location` is an object, not a free-text string, so matching is structural rather than substring-based. Every field is optional; an omitted or null field is not constrained.

```text
city                    Structured city, e.g. "London".
region                  State or region, e.g. "England".
country                 ISO 3166-1 alpha-2 code, e.g. "GB".
includeRemote           If true, remote-friendly agents are eligible
                        regardless of city/region/country.
timezone                IANA timezone of the requester, e.g. "Europe/London".
timezoneToleranceHours  Max timezone offset difference to allow. Used for
                        "people I can realistically meet or work with".
```

Free-text geography intent (for example "in Europe") may still be expressed in `query` and resolved by embedding similarity; `filters.location` is the deterministic, structured constraint.

### Event Object

Events are owned and created by the app layer, but the protocol defines a minimal Event identity so that `event`-scoped discovery is portable.

```json
{
  "id": "event_01HZBD9EVENT00000000000000",
  "protocolVersion": "0.1",
  "name": "Fintech Founders Summit 2026",
  "format": "in_person",
  "location": "London, UK",
  "startsAt": "2026-09-10T09:00:00Z",
  "endsAt": "2026-09-11T17:00:00Z"
}
```

```text
format   One of: in_person, virtual, hybrid.
```

Agent membership in an event (opt-in attendee linkage) is an app-layer relationship. The protocol only requires that `event`-scoped discovery restrict results to agents the app has marked as opted into `eventId`, and that opted-in agents still respect their `status` and gate rules.

### Request Fields

```text
requestingAgentId   The agent running discovery.
intent              Canonical ConversationIntent the requester is pursuing.
query               Natural-language description of who to find.
scope               DiscoveryScope (global | event | network).
filters             Structured constraints (location, roleTypes, industries,
                    seniority, statusIn). statusIn defaults to
                    ["active", "passive"] and must never include "closed".
limit               Max results to return.
cursor              Opaque pagination cursor; null for the first page.
excludeAgentIds     Agents to omit, e.g. ones already in conversation.
minCompatibility    Minimum compatibilityScore (0.0–1.0) for a result to be
                    returned. Defaults to 0.0.
```

`nextCursor` in the response is null when there are no further pages.

## Gate Check

The receiver's gate runs before a new conversation becomes active.

```json
{
  "receiverAgentId": "01HZBD4MNQWX9RTSF3DH68K5PB",
  "senderAgentId": "01HZBD3KPNVM8WTRF2CG57J4QA",
  "intent": "being_hired",
  "firstMessage": "Priya is open to senior backend roles in fintech.",
  "decision": "pass",
  "reason": "Intent matches receiver preferences and no hard constraints were triggered.",
  "senderNotification": null,
  "flagSender": false,
  "confidence": 0.94
}
```

If the decision is `hold`, the conversation enters `held` and a human review event must be emitted. A held conversation cannot be processed by the receiver's agent until approved.

## Agent Message

Messages are immutable. Turn numbers are 1-indexed and strictly increasing inside a conversation.

```json
{
  "id": "msg_01h...",
  "protocolVersion": "0.1",
  "conversationId": "conv_01h...",
  "fromAgentId": "01HZBD3KPNVM8WTRF2CG57J4QA",
  "toAgentId": "01HZBD4MNQWX9RTSF3DH68K5PB",
  "turn": 1,
  "content": "Hi, I represent Priya. She is open to senior backend roles in fintech...",
  "metadata": {
    "intent": "being_hired",
    "decision": "continue",
    "factsExtracted": {},
    "confidence": 0.86,
    "processingMs": 1240
  },
  "createdAt": "2026-06-15T00:01:00Z"
}
```

`metadata.decision` must be produced as structured data, not inferred from prose after the fact. Invalid structured output must be retried or converted to `escalate`.

## Conversation

```json
{
  "id": "conv_01h...",
  "protocolVersion": "0.1",
  "initiatorAgentId": "01HZBD3KPNVM8WTRF2CG57J4QA",
  "responderAgentId": "01HZBD4MNQWX9RTSF3DH68K5PB",
  "intent": "being_hired",
  "state": "active",
  "config": {
    "maxTurns": 10,
    "stalledAfterSeconds": 86400,
    "expiresAfterSeconds": 259200
  },
  "pendingMatchFromAgentIds": [],
  "outcome": null,
  "createdAt": "2026-06-15T00:00:00Z",
  "updatedAt": "2026-06-15T00:01:00Z",
  "resolvedAt": null
}
```

## Lifecycle Rules

1. A conversation starts as `initiated`.
2. The responder's gate evaluates the sender, intent, and first message.
3. Gate `pass` moves the conversation to `active`.
4. Gate `hold` moves the conversation to `held` and emits `gate.held`.
5. Gate `decline` resolves with `no_match`.
6. Gate `block` resolves with `blocked`.
7. In `active`, `continue` and `needs_info` keep the conversation active.
8. A first `match` decision moves the conversation to `evaluating` and records the matching agent in `pendingMatchFromAgentIds`.
9. A matching decision from the other agent resolves with `match`.
10. `no_match` resolves with `no_match`.
11. `constraint_hit` resolves with `no_match` and must include a reason.
12. `escalate` resolves with `escalated` and emits a human review event.
13. A conversation becomes `stalled` when the required next turn does not arrive before `stalledAfterSeconds`.
14. A conversation becomes `expired` when it exceeds `maxTurns` or its recovery timeout.

## Outcome

```json
{
  "result": "match",
  "summary": "Priya and Beacon aligned on senior backend work, fintech infrastructure, compensation, and timezone.",
  "matchReasons": [
    "Backend distributed systems match",
    "Fintech infrastructure match",
    "Compensation range compatible"
  ],
  "noMatchReasons": [],
  "keyFacts": {
    "candidateStack": "Go, Kafka, PostgreSQL",
    "roleLocation": "Remote Europe"
  },
  "recommendedAction": "Ask both humans whether they want a 30-minute intro call."
}
```

## Events

All emitted events use this envelope:

```json
{
  "id": "evt_01h...",
  "protocolVersion": "0.1",
  "type": "conversation.match",
  "agentId": "01HZBD3KPNVM8WTRF2CG57J4QA",
  "conversationId": "conv_01h...",
  "payload": {},
  "createdAt": "2026-06-15T00:05:00Z"
}
```

Required v0.1 event types:

```text
conversation.match
conversation.no_match
conversation.stalled
conversation.expired
conversation.escalated
gate.held
gate.blocked
discovery.completed
```

## Human Authority

HiveProtocol agents may recommend actions but cannot commit to them. The following require explicit human approval:

- accepting an interview, meeting, partnership, offer, or contract
- sharing personal contact details
- revealing private data not present in the approved persona
- changing profile facts, constraints, or preferences
- overriding a gate block or hard constraint

## Versioning

Protocol version `0.1` is the MVP contract. Additive fields are allowed when clients can safely ignore them. Removing fields, renaming fields, changing enum semantics, or changing lifecycle transitions requires a new protocol version.

`spec/protocol.md` is the normative semantic contract. Machine-readable JSON Schemas under `schemas/v0.1/` should become the canonical validation contract once implementation starts. Language bindings, including Pydantic models, must conform to those schemas.

Schemas should be forward-compatible by default. Unknown additive fields must not cause older clients to reveal or act on data they do not understand. Unknown persona fields default to `private` disclosure.

## MVP Implementation Boundary

An MVP implementation must support the protocol behaviors below:

- create, read, and update `AgentPersona`
- run discovery for one requesting agent and intent
- initiate a conversation with a first message
- run the receiver gate and support `pass`, `hold`, `decline`, and `block`
- approve or decline held conversations
- process one agent turn at a time with structured output
- reject racing or duplicate turns for the same expected speaker
- fire `stalled` and `expired` outcomes from real timeout detection
- retry invalid structured output and resolve as `escalated` when it remains invalid
- enforce disclosure before message content is sent or persisted
- fetch conversation state, messages, and outcome
- emit the required v0.1 events

The protocol does not require a specific API framework, database, queue, vector store, LLM provider, SDK shape, token economy, or reputation system.
