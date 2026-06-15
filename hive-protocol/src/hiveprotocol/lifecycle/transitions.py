from __future__ import annotations

from dataclasses import dataclass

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
) -> TransitionResult:
    if conversation.state != ConversationState.INITIATED:
        raise InvalidTransition("gate decisions only apply to initiated conversations")

    if decision == GateDecisionValue.PASS:
        return TransitionResult(conversation.model_copy(update={"state": ConversationState.ACTIVE}))
    if decision == GateDecisionValue.HOLD:
        return TransitionResult(
            conversation.model_copy(update={"state": ConversationState.HELD}),
            event_type="gate.held",
        )
    if decision == GateDecisionValue.DECLINE:
        return _resolve(conversation, OutcomeResult.NO_MATCH, reason, "conversation.no_match")
    if decision == GateDecisionValue.BLOCK:
        return _resolve(conversation, OutcomeResult.BLOCKED, reason, "gate.blocked")
    raise InvalidTransition(f"unsupported gate decision: {decision}")


def apply_turn_decision(
    conversation: Conversation,
    decision: TurnDecision,
    *,
    actor_agent_id: str,
    reason: str = "",
) -> TransitionResult:
    if conversation.state not in {ConversationState.ACTIVE, ConversationState.EVALUATING}:
        raise InvalidTransition("turn decisions apply only to active or evaluating conversations")

    if decision in {TurnDecision.CONTINUE, TurnDecision.NEEDS_INFO}:
        return TransitionResult(conversation.model_copy(update={"state": ConversationState.ACTIVE}))

    if decision == TurnDecision.MATCH:
        pending = list(conversation.pending_match_from_agent_ids)
        other_has_matched = pending and actor_agent_id not in pending
        if conversation.state == ConversationState.EVALUATING and other_has_matched:
            return _resolve(conversation, OutcomeResult.MATCH, reason or "Both agents matched.", "conversation.match")
        if actor_agent_id not in pending:
            pending.append(actor_agent_id)
        updated = conversation.model_copy(
            update={
                "state": ConversationState.EVALUATING,
                "pending_match_from_agent_ids": pending,
            },
        )
        return TransitionResult(updated)

    if decision in {TurnDecision.NO_MATCH, TurnDecision.CONSTRAINT_HIT}:
        return _resolve(conversation, OutcomeResult.NO_MATCH, reason or "No match.", "conversation.no_match")

    if decision == TurnDecision.ESCALATE:
        return _resolve(conversation, OutcomeResult.ESCALATED, reason or "Escalated.", "conversation.escalated")

    raise InvalidTransition(f"unsupported turn decision: {decision}")


def apply_held_review(
    conversation: Conversation,
    *,
    approved: bool,
    block_sender: bool = False,
    reason: str = "",
) -> TransitionResult:
    if conversation.state != ConversationState.HELD:
        raise InvalidTransition("held review applies only to held conversations")
    if approved:
        return TransitionResult(conversation.model_copy(update={"state": ConversationState.ACTIVE}))
    if block_sender:
        return _resolve(conversation, OutcomeResult.BLOCKED, reason or "Sender blocked.", "gate.blocked")
    return _resolve(conversation, OutcomeResult.NO_MATCH, reason or "Held conversation declined.", "conversation.no_match")


def apply_timeout(conversation: Conversation, *, expired: bool = False) -> TransitionResult:
    if conversation.state not in {ConversationState.ACTIVE, ConversationState.EVALUATING, ConversationState.STALLED}:
        raise InvalidTransition("timeouts apply only to active, evaluating, or stalled conversations")
    if expired or conversation.state == ConversationState.STALLED:
        updated = conversation.model_copy(update={"state": ConversationState.EXPIRED})
        return _resolve(updated, OutcomeResult.EXPIRED, "Conversation expired.", "conversation.expired")
    return TransitionResult(
        conversation.model_copy(update={"state": ConversationState.STALLED}),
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
) -> TransitionResult:
    outcome = ConversationOutcome(result=result, summary=summary)
    updated = conversation.model_copy(
        update={
            "state": ConversationState.RESOLVED,
            "outcome": outcome,
        },
    )
    return TransitionResult(updated, event_type=event_type)
