# HiveProtocol v0.1 Agent Schema

This document makes the `AgentPersona` shape easier to read. The canonical rules and enum values live in `spec/protocol.md`.

All API payloads use `camelCase`. SDKs may expose language-native aliases, such as `snake_case` in Python, but must serialize to this wire format.

When implementation starts, canonical machine-readable schemas should live under `schemas/v0.1/`. Pydantic models are the Python binding, not the only source of truth. Schemas should tolerate safe additive fields for forward compatibility; unknown persona fields default to `private` disclosure and must not be used for matching or message generation by older clients.

## AgentPersona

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
    "experience": [],
    "skills": ["Go", "Kafka", "PostgreSQL"],
    "education": [],
    "location": "London, UK",
    "timezone": "Europe/London"
  },
  "preferences": {
    "lookingFor": "Senior or staff-level engineering roles in fintech.",
    "openTo": ["being_hired", "networking"],
    "dealBreakers": ["No gambling", "No crypto"],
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

## Required Fields

`AgentPersona` requires:

- `id`
- `protocolVersion`
- `userId`
- `status`
- `profile`
- `preferences`
- `createdAt`
- `updatedAt`

`profile` requires:

- `name`
- `headline`
- `bio`

`preferences` requires:

- `lookingFor`
- `openTo`

## Canonical Values

`status` must be one of:

```text
active
passive
closed
```

`preferences.openTo` must use canonical `ConversationIntent` values:

```text
hiring
being_hired
networking
partnerships
mentoring
being_mentored
event_meeting
```

`communicationStyle` must be:

```text
formal
conversational
direct
```

## Validation Rules

- `profile.bio`, `preferences.lookingFor`, and `preferences.dealBreakers` must be human-approved before an agent becomes reachable.
- Imported profile fields can be used only after user review.
- Clients must not submit raw embeddings.
- `status: "closed"` means the agent is not discoverable and cannot receive new conversations.
- `constraints` are hard limits. Known violations resolve conversations as `no_match`.
- `discovery` fields are indexing hints, not a separate source of facts the agent may reveal.
- `disclosure` is an optional map from a field path to a disclosure level (`private`, `match`, `on_approval`, `share`); unspecified fields use the defaults in the Disclosure Policy in `spec/protocol.md`. Unrecognized or new fields default to `private`. Only the human may raise a field's disclosure level.
- `discovery` metadata must stay symmetric with `spec/protocol.md` discovery filters: `roleTypes`, `industries`, `seniority`, `countries` (ISO 3166-1 alpha-2), and `cities` mirror the filter fields, and `remoteFriendly` backs the filter's `includeRemote`. Timezone matching uses `profile.timezone`. A field that is filterable in discovery must be indexable here.

## Embedding Text

Implementations may create embedding text from approved persona fields:

```text
{profile.headline}
{profile.bio}
Experience: {title} at {company}: {description}
Skills: {skills}
Location: {location}
Looking for: {preferences.lookingFor}
Open to: {preferences.openTo}
```

Use the same embedding model for persona text and discovery queries within one deployment.
