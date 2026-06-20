from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from hiveprotocol.models import (
    AgentMessage,
    Conversation,
    ConversationOutcome,
    ConversationState,
    GateDecisionValue,
    OutcomeResult,
    TurnDecision,
)


class InvalidTransition(ValueError):
    """Raised when a protocol lifecycle transition is not allowed."""


@dataclass(frozen=True)
class TransitionResult:
    conversation: Conversation
    event_type: str | None = None


def apply_gate_decision(
    conversation: Conversation,
    decision: GateDecisionValue,
    *,
    reason: str,
    now: datetime | None = None,
) -> TransitionResult:
    if conversation.state != ConversationState.INITIATED:
        raise InvalidTransition("gate decisions only apply to initiated conversations")

    if decision == GateDecisionValue.PASS:
        return TransitionResult(_update(conversation, now=now, state=ConversationState.ACTIVE))
    if decision == GateDecisionValue.HOLD:
        return TransitionResult(
            _update(conversation, now=now, state=ConversationState.HELD),
            event_type="gate.held",
        )
    if decision == GateDecisionValue.DECLINE:
        return _resolve(
            conversation,
            OutcomeResult.NO_MATCH,
            reason,
            "conversation.no_match",
            now=now,
        )
    if decision == GateDecisionValue.BLOCK:
        return _resolve(conversation, OutcomeResult.BLOCKED, reason, "gate.blocked", now=now)
    raise InvalidTransition(f"unsupported gate decision: {decision}")


def apply_turn_decision(
    conversation: Conversation,
    decision: TurnDecision,
    *,
    actor_agent_id: str,
    reason: str = "",
    now: datetime | None = None,
) -> TransitionResult:
    if conversation.state not in {ConversationState.ACTIVE, ConversationState.EVALUATING}:
        raise InvalidTransition("turn decisions apply only to active or evaluating conversations")

    if decision in {TurnDecision.CONTINUE, TurnDecision.NEEDS_INFO}:
        return TransitionResult(_update(conversation, now=now, state=ConversationState.ACTIVE))

    if decision == TurnDecision.MATCH:
        pending = list(conversation.pending_match_from_agent_ids)
        other_has_matched = pending and actor_agent_id not in pending
        if conversation.state == ConversationState.EVALUATING and other_has_matched:
            return _resolve(
                conversation,
                OutcomeResult.MATCH,
                reason or "Both agents matched.",
                "conversation.match",
                now=now,
            )
        if actor_agent_id not in pending:
            pending.append(actor_agent_id)
        updated = _update(
            conversation,
            now=now,
            state=ConversationState.EVALUATING,
            pending_match_from_agent_ids=pending,
        )
        return TransitionResult(updated)

    if decision in {TurnDecision.NO_MATCH, TurnDecision.CONSTRAINT_HIT}:
        return _resolve(
            conversation,
            OutcomeResult.NO_MATCH,
            reason or "No match.",
            "conversation.no_match",
            now=now,
        )

    if decision == TurnDecision.ESCALATE:
        return _resolve(
            conversation,
            OutcomeResult.ESCALATED,
            reason or "Escalated.",
            "conversation.escalated",
            now=now,
        )

    raise InvalidTransition(f"unsupported turn decision: {decision}")


def apply_held_review(
    conversation: Conversation,
    *,
    approved: bool,
    block_sender: bool = False,
    reason: str = "",
    now: datetime | None = None,
) -> TransitionResult:
    if conversation.state != ConversationState.HELD:
        raise InvalidTransition("held review applies only to held conversations")
    if approved:
        return TransitionResult(_update(conversation, now=now, state=ConversationState.ACTIVE))
    if block_sender:
        return _resolve(
            conversation,
            OutcomeResult.BLOCKED,
            reason or "Sender blocked.",
            "gate.blocked",
            now=now,
        )
    return _resolve(
        conversation,
        OutcomeResult.NO_MATCH,
        reason or "Held conversation declined.",
        "conversation.no_match",
        now=now,
    )


def apply_timeout(
    conversation: Conversation,
    *,
    expired: bool = False,
    now: datetime | None = None,
) -> TransitionResult:
    timeout_states = {
        ConversationState.ACTIVE,
        ConversationState.EVALUATING,
        ConversationState.STALLED,
    }
    if conversation.state not in timeout_states:
        raise InvalidTransition(
            "timeouts apply only to active, evaluating, or stalled conversations",
        )
    if expired or conversation.state == ConversationState.STALLED:
        updated = _update(conversation, now=now, state=ConversationState.EXPIRED)
        return _resolve(
            updated,
            OutcomeResult.EXPIRED,
            "Conversation expired.",
            "conversation.expired",
            now=now,
        )
    return TransitionResult(
        _update(conversation, now=now, state=ConversationState.STALLED),
        event_type="conversation.stalled",
    )


def expected_next_speaker(conversation: Conversation, messages: list[AgentMessage]) -> str:
    if not messages:
        return conversation.initiator_agent_id
    last_sender = messages[-1].from_agent_id
    if last_sender == conversation.initiator_agent_id:
        return conversation.responder_agent_id
    if last_sender == conversation.responder_agent_id:
        return conversation.initiator_agent_id
    raise InvalidTransition("last message sender is not part of this conversation")


def validate_next_speaker(
    conversation: Conversation,
    messages: list[AgentMessage],
    actor_agent_id: str,
) -> None:
    expected = expected_next_speaker(conversation, messages)
    if actor_agent_id != expected:
        raise InvalidTransition(f"expected next speaker {expected}, got {actor_agent_id}")


def _resolve(
    conversation: Conversation,
    result: OutcomeResult,
    summary: str,
    event_type: str,
    *,
    now: datetime | None = None,
) -> TransitionResult:
    outcome = ConversationOutcome(result=result, summary=summary)
    timestamp = _now(now)
    updated = _update(
        conversation,
        now=timestamp,
        state=ConversationState.RESOLVED,
        outcome=outcome,
        resolved_at=timestamp,
    )
    return TransitionResult(updated, event_type=event_type)


def _update(conversation: Conversation, *, now: datetime | None = None, **changes) -> Conversation:
    return conversation.model_copy(update={**changes, "updated_at": _now(now)})


def _now(now: datetime | None) -> datetime:
    if now is None:
        return datetime.now(UTC)
    if now.tzinfo is None:
        raise InvalidTransition("transition timestamps must be timezone-aware")
    return now
