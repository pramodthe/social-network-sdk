from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from examples.reference.worker.in_memory import InMemoryTurnWorker, scan_conversation_timeouts
from hiveprotocol.discovery import (
    compatibility_score,
    hard_constraint_violations,
    persona_to_embedding_text,
)
from hiveprotocol.gate import validate_gate_decision
from hiveprotocol.models import (
    AgentPersona,
    Conversation,
    ConversationState,
    DiscoveryRequest,
    GateDecision,
    GateDecisionValue,
    OutcomeResult,
)

ROOT = Path(__file__).resolve().parents[1]


def payload(name: str) -> dict:
    with (ROOT / "examples" / "payloads" / "valid" / name).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def test_persona_to_embedding_text_uses_approved_fields() -> None:
    persona = AgentPersona.model_validate(payload("agent_persona.json"))
    text = persona_to_embedding_text(persona)
    assert "Senior Backend Engineer" in text
    assert "Skills: Go, Kafka, PostgreSQL" in text


def test_compatibility_score_respects_structured_filters() -> None:
    request = DiscoveryRequest.model_validate(payload("discovery_request.json"))
    persona = AgentPersona.model_validate(payload("agent_persona.json"))
    assert compatibility_score(request, persona) == 1.0


def test_hard_constraint_precheck_returns_non_disclosing_violation_codes() -> None:
    persona_payload = payload("agent_persona.json")
    persona_payload["constraints"]["locationsOnly"] = ["London"]
    persona = AgentPersona.model_validate(persona_payload)
    violations = hard_constraint_violations(
        persona,
        compensation=100_000,
        location="New York",
        remote=False,
        company="ExampleCo",
        visa_sponsorship=False,
    )

    assert "compensation_below_minimum" in violations
    assert "location_not_allowed" in violations
    assert all("120000" not in violation for violation in violations)


def test_gate_cannot_pass_unsupported_intent() -> None:
    receiver = AgentPersona.model_validate(payload("agent_persona.json"))
    gate_payload = payload("gate_decision.json")
    gate_payload["receiverAgentId"] = receiver.id
    gate_payload["intent"] = "hiring"
    decision = GateDecision.model_validate(gate_payload)
    with pytest.raises(ValueError):
        validate_gate_decision(receiver, decision)


def test_closed_agent_gate_must_decline() -> None:
    receiver_payload = payload("agent_persona.json")
    receiver_payload["status"] = "closed"
    receiver = AgentPersona.model_validate(receiver_payload)
    gate_payload = payload("gate_decision.json")
    gate_payload["receiverAgentId"] = receiver.id
    gate_payload["decision"] = GateDecisionValue.PASS
    decision = GateDecision.model_validate(gate_payload)
    with pytest.raises(ValueError):
        validate_gate_decision(receiver, decision)


def test_reference_worker_idempotency_and_stale_lease_recovery() -> None:
    worker = InMemoryTurnWorker(lease_seconds=1)
    first = worker.enqueue("conv", "agent_a", "same-key")
    second = worker.enqueue("conv", "agent_a", "same-key")
    assert first.id == second.id

    now = datetime.now(UTC)
    claimed = worker.claim(now=now)
    assert claimed is not None
    assert worker.claim(now=now) is None

    reclaimed = worker.claim(now=now + timedelta(seconds=2))
    assert reclaimed is not None
    assert reclaimed.id == first.id


def test_reference_timeout_scanner_stalls_and_expires_conversations() -> None:
    active_payload = payload("conversation.json")
    active_payload["state"] = "active"
    active_payload["updatedAt"] = "2026-06-20T00:00:00Z"
    active_payload["config"] = {
        "maxTurns": 10,
        "stalledAfterSeconds": 60,
        "expiresAfterSeconds": 120,
    }
    active = Conversation.model_validate(active_payload)
    stalled_payload = {**active_payload, "state": "stalled", "updatedAt": "2026-06-20T00:00:00Z"}
    stalled = Conversation.model_validate(stalled_payload)

    transitions = scan_conversation_timeouts(
        [active, stalled],
        now=datetime(2026, 6, 20, 0, 3, tzinfo=UTC),
    )

    assert len(transitions) == 2
    assert transitions[0].conversation.state == ConversationState.STALLED
    assert transitions[0].event_type == "conversation.stalled"
    assert transitions[1].conversation.state == ConversationState.RESOLVED
    assert transitions[1].conversation.outcome is not None
    assert transitions[1].conversation.outcome.result == OutcomeResult.EXPIRED


def test_reference_timeout_scanner_ignores_fresh_conversations() -> None:
    active_payload = payload("conversation.json")
    active_payload["state"] = "active"
    active_payload["updatedAt"] = "2026-06-20T00:02:30Z"
    active_payload["config"] = {
        "maxTurns": 10,
        "stalledAfterSeconds": 60,
        "expiresAfterSeconds": 120,
    }
    transitions = scan_conversation_timeouts(
        [Conversation.model_validate(active_payload)],
        now=datetime(2026, 6, 20, 0, 3, tzinfo=UTC),
    )
    assert transitions == []
