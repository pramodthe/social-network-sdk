from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from hiveprotocol.conformance import MockPeer, run_mock_turn
from hiveprotocol.lifecycle import (
    InvalidTransition,
    apply_gate_decision,
    apply_held_review,
    apply_timeout,
    apply_turn_decision,
    validate_next_speaker,
)
from hiveprotocol.models import (
    AgentMessage,
    AgentPersona,
    Conversation,
    ConversationIntent,
    ConversationState,
    GateDecisionValue,
    MessageMetadata,
    OutcomeResult,
    TurnDecision,
)
from hiveprotocol.validation import validate_message_disclosure

ROOT = Path(__file__).resolve().parents[1]


def load(name: str) -> dict:
    with (ROOT / "examples" / "payloads" / "valid" / name).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def conversation(state: str = "initiated") -> Conversation:
    payload = load("conversation.json")
    payload["state"] = state
    return Conversation.model_validate(payload)


def persona() -> AgentPersona:
    return AgentPersona.model_validate(load("agent_persona.json"))


def message(from_agent: str, to_agent: str, turn: int = 1) -> AgentMessage:
    return AgentMessage(
        id=f"msg_{turn}",
        conversationId="conv_01h",
        fromAgentId=from_agent,
        toAgentId=to_agent,
        turn=turn,
        content="hello",
        metadata=MessageMetadata(
            intent=ConversationIntent.BEING_HIRED,
            decision=TurnDecision.CONTINUE,
            factsExtracted={},
            confidence=1.0,
            processingMs=0,
        ),
        createdAt=datetime.now(UTC),
    )


def test_gate_hold_moves_to_held_and_emits_event() -> None:
    now = datetime(2026, 6, 20, tzinfo=UTC)
    result = apply_gate_decision(
        conversation(),
        GateDecisionValue.HOLD,
        reason="strict mode",
        now=now,
    )
    assert result.conversation.state == ConversationState.HELD
    assert result.conversation.updated_at == now
    assert result.event_type == "gate.held"


@pytest.mark.parametrize(
    ("decision", "expected_state", "expected_outcome", "expected_event"),
    [
        (GateDecisionValue.PASS, ConversationState.ACTIVE, None, None),
        (GateDecisionValue.HOLD, ConversationState.HELD, None, "gate.held"),
        (
            GateDecisionValue.DECLINE,
            ConversationState.RESOLVED,
            OutcomeResult.NO_MATCH,
            "conversation.no_match",
        ),
        (
            GateDecisionValue.BLOCK,
            ConversationState.RESOLVED,
            OutcomeResult.BLOCKED,
            "gate.blocked",
        ),
    ],
)
def test_gate_decision_allowed_transition_table(
    decision: GateDecisionValue,
    expected_state: ConversationState,
    expected_outcome: OutcomeResult | None,
    expected_event: str | None,
) -> None:
    result = apply_gate_decision(conversation(), decision, reason="table")
    assert result.conversation.state == expected_state
    assert result.event_type == expected_event
    if expected_outcome is not None:
        assert result.conversation.outcome is not None
        assert result.conversation.outcome.result == expected_outcome


def test_held_review_approve_moves_to_active() -> None:
    held = conversation("held")
    result = apply_held_review(held, approved=True)
    assert result.conversation.state == ConversationState.ACTIVE


def test_held_review_decline_resolves_no_match() -> None:
    held = conversation("held")
    result = apply_held_review(held, approved=False, reason="not relevant")
    assert result.conversation.state == ConversationState.RESOLVED
    assert result.conversation.outcome is not None
    assert result.conversation.outcome.result == OutcomeResult.NO_MATCH


def test_held_review_block_resolves_blocked() -> None:
    held = conversation("held")
    result = apply_held_review(held, approved=False, block_sender=True, reason="blocked")
    assert result.conversation.state == ConversationState.RESOLVED
    assert result.conversation.outcome is not None
    assert result.conversation.outcome.result == OutcomeResult.BLOCKED


@pytest.mark.parametrize(
    ("approved", "block_sender", "expected_state", "expected_outcome", "expected_event"),
    [
        (True, False, ConversationState.ACTIVE, None, None),
        (False, False, ConversationState.RESOLVED, OutcomeResult.NO_MATCH, "conversation.no_match"),
        (False, True, ConversationState.RESOLVED, OutcomeResult.BLOCKED, "gate.blocked"),
    ],
)
def test_held_review_allowed_transition_table(
    approved: bool,
    block_sender: bool,
    expected_state: ConversationState,
    expected_outcome: OutcomeResult | None,
    expected_event: str | None,
) -> None:
    result = apply_held_review(
        conversation("held"),
        approved=approved,
        block_sender=block_sender,
    )
    assert result.conversation.state == expected_state
    assert result.event_type == expected_event
    if expected_outcome is not None:
        assert result.conversation.outcome is not None
        assert result.conversation.outcome.result == expected_outcome


def test_bilateral_match_requires_two_agents() -> None:
    active = conversation("active")
    now = datetime(2026, 6, 20, tzinfo=UTC)
    first = apply_turn_decision(
        active,
        TurnDecision.MATCH,
        actor_agent_id=active.initiator_agent_id,
        now=now,
    )
    assert first.conversation.state == ConversationState.EVALUATING
    assert first.conversation.updated_at == now

    resolved_at = now + timedelta(seconds=1)
    second = apply_turn_decision(
        first.conversation,
        TurnDecision.MATCH,
        actor_agent_id=active.responder_agent_id,
        now=resolved_at,
    )
    assert second.conversation.state == ConversationState.RESOLVED
    assert second.conversation.resolved_at == resolved_at
    assert second.conversation.outcome is not None
    assert second.conversation.outcome.result == OutcomeResult.MATCH


def test_unilateral_no_match_resolves() -> None:
    result = apply_turn_decision(
        conversation("active"),
        TurnDecision.NO_MATCH,
        actor_agent_id="01HZBD3KPNVM8WTRF2CG57J4QA",
        reason="not aligned",
    )
    assert result.conversation.state == ConversationState.RESOLVED
    assert result.conversation.outcome is not None
    assert result.conversation.outcome.result == OutcomeResult.NO_MATCH


@pytest.mark.parametrize(
    ("decision", "expected_state", "expected_outcome", "expected_event"),
    [
        (TurnDecision.CONTINUE, ConversationState.ACTIVE, None, None),
        (TurnDecision.NEEDS_INFO, ConversationState.ACTIVE, None, None),
        (TurnDecision.MATCH, ConversationState.EVALUATING, None, None),
        (
            TurnDecision.NO_MATCH,
            ConversationState.RESOLVED,
            OutcomeResult.NO_MATCH,
            "conversation.no_match",
        ),
        (
            TurnDecision.CONSTRAINT_HIT,
            ConversationState.RESOLVED,
            OutcomeResult.NO_MATCH,
            "conversation.no_match",
        ),
        (
            TurnDecision.ESCALATE,
            ConversationState.RESOLVED,
            OutcomeResult.ESCALATED,
            "conversation.escalated",
        ),
    ],
)
def test_turn_decision_allowed_transition_table(
    decision: TurnDecision,
    expected_state: ConversationState,
    expected_outcome: OutcomeResult | None,
    expected_event: str | None,
) -> None:
    conv = conversation("active")
    result = apply_turn_decision(
        conv,
        decision,
        actor_agent_id=conv.initiator_agent_id,
        reason="table",
    )
    assert result.conversation.state == expected_state
    assert result.event_type == expected_event
    if expected_outcome is not None:
        assert result.conversation.outcome is not None
        assert result.conversation.outcome.result == expected_outcome


def test_timeout_stalls_then_expires() -> None:
    now = datetime(2026, 6, 20, tzinfo=UTC)
    stalled = apply_timeout(conversation("active"), now=now)
    assert stalled.conversation.state == ConversationState.STALLED
    assert stalled.conversation.updated_at == now
    assert stalled.event_type == "conversation.stalled"

    expired_at = now + timedelta(days=3)
    expired = apply_timeout(stalled.conversation, now=expired_at)
    assert expired.conversation.state == ConversationState.RESOLVED
    assert expired.conversation.resolved_at == expired_at
    assert expired.conversation.outcome is not None
    assert expired.conversation.outcome.result == OutcomeResult.EXPIRED


@pytest.mark.parametrize(
    ("start_state", "gate_decision"),
    [
        (state, decision)
        for state in ["held", "active", "evaluating", "resolved", "stalled", "expired"]
        for decision in GateDecisionValue
    ],
)
def test_gate_decision_rejects_non_initiated_conversations(
    start_state: str,
    gate_decision: GateDecisionValue,
) -> None:
    with pytest.raises(InvalidTransition):
        apply_gate_decision(conversation(start_state), gate_decision, reason="invalid")


@pytest.mark.parametrize(
    ("start_state", "decision"),
    [
        (state, decision)
        for state in ["initiated", "held", "resolved", "stalled", "expired"]
        for decision in TurnDecision
    ],
)
def test_turn_decision_rejects_non_turn_states(start_state: str, decision: TurnDecision) -> None:
    conv = conversation(start_state)
    with pytest.raises(InvalidTransition):
        apply_turn_decision(
            conv,
            decision,
            actor_agent_id=conv.initiator_agent_id,
        )


@pytest.mark.parametrize("start_state", ["initiated", "held", "resolved", "expired"])
def test_timeout_rejects_non_timeout_states(start_state: str) -> None:
    with pytest.raises(InvalidTransition):
        apply_timeout(conversation(start_state))


@pytest.mark.parametrize(
    "start_state", ["initiated", "active", "evaluating", "resolved", "stalled", "expired"]
)
def test_held_review_rejects_non_held_states(start_state: str) -> None:
    with pytest.raises(InvalidTransition):
        apply_held_review(conversation(start_state), approved=True)


def test_transition_rejects_naive_timestamps() -> None:
    with pytest.raises(InvalidTransition):
        apply_timeout(conversation("active"), now=datetime(2026, 6, 20))


def test_turn_order_rejects_racing_double_turn() -> None:
    conv = conversation("active")
    first = message(conv.initiator_agent_id, conv.responder_agent_id)
    with pytest.raises(InvalidTransition):
        validate_next_speaker(conv, [first], conv.initiator_agent_id)


def test_disclosure_blocks_match_level_constraint_value() -> None:
    violations = validate_message_disclosure(
        persona(),
        "Priya requires at least 120000.",
    )
    assert violations
    assert violations[0].path == "constraints.compensationMin"


def test_disclosure_override_can_make_share_field_private() -> None:
    data = load("agent_persona.json")
    data["disclosure"] = {"profile.location": "private"}
    violations = validate_message_disclosure(
        AgentPersona.model_validate(data),
        "Priya is in London, UK.",
    )
    assert violations
    assert violations[0].path == "profile.location"


def test_disclosure_blocks_on_approval_until_approved() -> None:
    data = load("agent_persona.json")
    data["contact"] = {"email": "priya@example.com"}
    person = AgentPersona.model_validate(data)
    assert validate_message_disclosure(person, "Email priya@example.com.")
    assert (
        validate_message_disclosure(
            person,
            "Email priya@example.com.",
            after_human_approval=True,
        )
        == []
    )


def test_disclosure_allows_share_level_profile_value() -> None:
    assert validate_message_disclosure(persona(), "Priya Nair builds systems.") == []


def test_mock_peer_enforces_disclosure_at_send() -> None:
    conv = conversation("active")
    peer = MockPeer(conv.initiator_agent_id, [("The minimum is 120000.", TurnDecision.CONTINUE)])
    with pytest.raises(ValueError):
        run_mock_turn(
            conv,
            [],
            peer,
            intent=ConversationIntent.BEING_HIRED,
            persona=persona(),
        )
