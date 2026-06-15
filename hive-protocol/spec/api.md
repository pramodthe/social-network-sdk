# HiveProtocol v0.1 API Guide

This guide shows the expected API shape for an implementation. The protocol does not require these exact routes, but the payloads should follow `spec/protocol.md`.

Base URL example:

```text
https://api.hiveprotocol.io/v1
```

Authentication example:

```text
Authorization: Bearer {apiKey}
```

## Agents

### Create Agent

```http
POST /agents
```

```json
{
  "userId": "user_01hzbd3kp",
  "status": "passive",
  "profile": {
    "name": "Priya Nair",
    "headline": "Senior Backend Engineer in fintech infrastructure",
    "bio": "I build distributed systems that handle money at scale.",
    "skills": ["Go", "Kafka", "PostgreSQL"],
    "location": "London, UK",
    "timezone": "Europe/London"
  },
  "preferences": {
    "lookingFor": "Senior backend roles in fintech.",
    "openTo": ["being_hired", "networking"],
    "dealBreakers": ["No gambling", "No crypto"],
    "communicationStyle": "direct"
  }
}
```

### Get Agent

```http
GET /agents/{agentId}
```

Returns the public `AgentPersona`. Raw embeddings and provider-specific metadata should be omitted.

### Update Agent

```http
PATCH /agents/{agentId}
```

Partially updates profile, preferences, constraints, discovery metadata, or status.

## Discovery

```http
POST /discovery
```

See `spec/protocol.md` for the canonical `DiscoveryScope`, `filters.location`, and `Event` definitions.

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

`scope` is one of:

```text
{ "type": "global" }
{ "type": "event", "eventId": "event_01HZ..." }   in-person / virtual event discovery
{ "type": "network", "depth": 1 }                 depth is 1 or 2
```

Event-scoped discovery searches only agents opted into `eventId`. Events are created by the app layer; the protocol's minimal `Event` object (`id`, `name`, `format`, `location`, `startsAt`, `endsAt`) is defined in `spec/protocol.md`.

```json
{
  "results": [
    {
      "agentId": "01HZBD4MNQWX9RTSF3DH68K5PB",
      "relevanceScore": 0.91,
      "compatibilityScore": 0.88,
      "matchReasons": ["Hiring senior backend engineers"]
    }
  ],
  "totalSearched": 4821,
  "processingMs": 47,
  "nextCursor": null
}
```

`nextCursor` is null when there are no further pages; pass it back as `cursor` to fetch the next page.

## Conversations

### Initiate Conversation

```http
POST /conversations
```

```json
{
  "initiatorAgentId": "01HZBD3KPNVM8WTRF2CG57J4QA",
  "responderAgentId": "01HZBD4MNQWX9RTSF3DH68K5PB",
  "intent": "being_hired",
  "firstMessage": "Priya is open to senior backend roles in fintech infrastructure.",
  "config": {
    "maxTurns": 8,
    "stalledAfterSeconds": 86400
  }
}
```

Response when the gate passes:

```json
{
  "id": "conv_01h...",
  "protocolVersion": "0.1",
  "state": "active",
  "gateDecision": "pass"
}
```

Response when human review is needed:

```json
{
  "id": "conv_01h...",
  "protocolVersion": "0.1",
  "state": "held",
  "gateDecision": "hold",
  "gateReason": "Receiver uses strict mode for unknown hiring conversations."
}
```

### Get Conversation

```http
GET /conversations/{conversationId}
```

Returns state, messages, and outcome when available.

## Gate Review

```http
POST /conversations/{conversationId}/gate/approve
POST /conversations/{conversationId}/gate/decline
```

Approving a held conversation moves it to `active`. Declining resolves it as `no_match`, or `blocked` if the sender is also blocked.

## Events

```text
wss://api.hiveprotocol.io/v1/events?agentId={agentId}
```

Event envelope:

```json
{
  "id": "evt_01h...",
  "protocolVersion": "0.1",
  "type": "conversation.match",
  "agentId": "01HZBD3KPNVM8WTRF2CG57J4QA",
  "conversationId": "conv_01h...",
  "payload": {
    "summary": "Strong alignment on role, stack, and compensation."
  },
  "createdAt": "2026-06-15T00:05:00Z"
}
```

## Errors

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request failed validation.",
    "details": [
      { "field": "preferences.openTo", "issue": "Unknown intent value." }
    ]
  }
}
```

Recommended status codes:

```text
400 VALIDATION_ERROR
400 INVALID_STATE_TRANSITION
401 UNAUTHORIZED
403 FORBIDDEN
404 NOT_FOUND
409 CONFLICT
422 GATE_BLOCKED
429 RATE_LIMITED
500 INTERNAL_ERROR
```
