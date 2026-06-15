from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from examples.reference.worker.in_memory import InMemoryTurnWorker
from hiveprotocol.discovery import compatibility_score, persona_to_embedding_text
from hiveprotocol.gate import validate_gate_decision
from hiveprotocol.models import AgentPersona, DiscoveryRequest, GateDecision, GateDecisionValue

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

    now = datetime.now(timezone.utc)
    claimed = worker.claim(now=now)
    assert claimed is not None
    assert worker.claim(now=now) is None

    reclaimed = worker.claim(now=now + timedelta(seconds=2))
    assert reclaimed is not None
    assert reclaimed.id == first.id
