from __future__ import annotations

from enum import StrEnum


class ProtocolEnum(StrEnum):
    """String enum that serializes directly to the wire value."""


class AgentStatus(ProtocolEnum):
    ACTIVE = "active"
    PASSIVE = "passive"
    CLOSED = "closed"


class ConversationIntent(ProtocolEnum):
    HIRING = "hiring"
    BEING_HIRED = "being_hired"
    NETWORKING = "networking"
    PARTNERSHIPS = "partnerships"
    MENTORING = "mentoring"
    BEING_MENTORED = "being_mentored"
    EVENT_MEETING = "event_meeting"


class ConversationState(ProtocolEnum):
    INITIATED = "initiated"
    HELD = "held"
    ACTIVE = "active"
    EVALUATING = "evaluating"
    RESOLVED = "resolved"
    STALLED = "stalled"
    EXPIRED = "expired"


class TurnDecision(ProtocolEnum):
    CONTINUE = "continue"
    NEEDS_INFO = "needs_info"
    MATCH = "match"
    NO_MATCH = "no_match"
    CONSTRAINT_HIT = "constraint_hit"
    ESCALATE = "escalate"


class GateDecisionValue(ProtocolEnum):
    PASS = "pass"
    HOLD = "hold"
    DECLINE = "decline"
    BLOCK = "block"


class OutcomeResult(ProtocolEnum):
    MATCH = "match"
    NO_MATCH = "no_match"
    BLOCKED = "blocked"
    EXPIRED = "expired"
    ESCALATED = "escalated"


class DisclosureLevel(ProtocolEnum):
    PRIVATE = "private"
    MATCH = "match"
    ON_APPROVAL = "on_approval"
    SHARE = "share"


class CommunicationStyle(ProtocolEnum):
    FORMAL = "formal"
    CONVERSATIONAL = "conversational"
    DIRECT = "direct"
