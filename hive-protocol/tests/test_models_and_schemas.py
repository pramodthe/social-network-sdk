from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from hiveprotocol.models import (
    AgentMessage,
    AgentPersona,
    Conversation,
    DiscoveryRequest,
    DiscoveryResult,
    GateDecision,
    HiveEvent,
    MessageMetadata,
)
from hiveprotocol.validation import SchemaValidationError, disclosure_for_path, validate_schema

ROOT = Path(__file__).resolve().parents[1]
PAYLOADS = ROOT / "examples" / "payloads"


def load_payload(path: str) -> dict:
    with (PAYLOADS / path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


@pytest.mark.parametrize(
    ("schema_name", "fixture"),
    [
        ("agent-persona", "valid/agent_persona.json"),
        ("discovery-request", "valid/discovery_request.json"),
        ("discovery-result", "valid/discovery_result.json"),
        ("gate-decision", "valid/gate_decision.json"),
        ("conversation", "valid/conversation.json"),
        ("message", "valid/message.json"),
        ("event", "valid/event.json"),
    ],
)
def test_valid_payloads_match_canonical_schemas(schema_name: str, fixture: str) -> None:
    validate_schema(schema_name, load_payload(fixture))


def test_invalid_persona_fixture_fails_schema() -> None:
    with pytest.raises(SchemaValidationError):
        validate_schema("agent-persona", load_payload("invalid/agent_persona_missing_bio.json"))


def test_invalid_disclosure_fixture_fails_schema() -> None:
    with pytest.raises(SchemaValidationError):
        validate_schema("agent-persona", load_payload("invalid/agent_persona_bad_disclosure.json"))


def test_invalid_discovery_fixture_fails_schema() -> None:
    with pytest.raises(SchemaValidationError):
        validate_schema("discovery-request", load_payload("invalid/discovery_includes_closed.json"))


def test_pydantic_binding_accepts_forward_compatible_persona_field() -> None:
    payload = load_payload("valid/agent_persona.json")
    persona = AgentPersona.model_validate(payload)
    assert (
        persona.extra_fields()["experimentalFutureField"]
        == "must default to private in older clients"
    )
    assert disclosure_for_path(persona, "experimentalFutureField").value == "private"


@pytest.mark.parametrize(
    ("schema_name", "model", "fixture"),
    [
        ("agent-persona", AgentPersona, "valid/agent_persona.json"),
        ("discovery-request", DiscoveryRequest, "valid/discovery_request.json"),
        ("discovery-result", DiscoveryResult, "valid/discovery_result.json"),
        ("gate-decision", GateDecision, "valid/gate_decision.json"),
        ("conversation", Conversation, "valid/conversation.json"),
        ("message", AgentMessage, "valid/message.json"),
        ("event", HiveEvent, "valid/event.json"),
    ],
)
def test_pydantic_bindings_dump_to_canonical_schemas(schema_name: str, model, fixture: str) -> None:
    instance = model.model_validate(load_payload(fixture))
    validate_schema(schema_name, instance.model_dump(mode="json", by_alias=True))


def test_pydantic_binding_rejects_closed_discovery_filter() -> None:
    with pytest.raises(ValidationError):
        DiscoveryRequest.model_validate(load_payload("invalid/discovery_includes_closed.json"))


def test_pydantic_binding_rejects_invalid_enum_value() -> None:
    payload = load_payload("valid/agent_persona.json")
    payload["status"] = "sleeping"
    with pytest.raises(ValidationError):
        AgentPersona.model_validate(payload)


def test_pydantic_binding_rejects_wrong_protocol_version() -> None:
    payload = load_payload("valid/conversation.json")
    payload["protocolVersion"] = "0.2"
    with pytest.raises(ValidationError):
        Conversation.model_validate(payload)


def test_pydantic_binding_rejects_out_of_range_confidence() -> None:
    payload = load_payload("valid/message.json")
    payload["metadata"]["confidence"] = 1.1
    with pytest.raises(ValidationError):
        AgentMessage.model_validate(payload)


def test_pydantic_binding_rejects_non_positive_discovery_limit() -> None:
    payload = load_payload("valid/discovery_request.json")
    payload["limit"] = 0
    with pytest.raises(ValidationError):
        DiscoveryRequest.model_validate(payload)


def test_pydantic_binding_rejects_negative_processing_time() -> None:
    with pytest.raises(ValidationError):
        MessageMetadata(
            intent="being_hired",
            decision="continue",
            factsExtracted={},
            confidence=1.0,
            processingMs=-1,
        )
