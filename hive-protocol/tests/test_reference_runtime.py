from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from examples.reference.runtime import ReferenceRuntimeAdapter
from hiveprotocol.models import (
    AgentMessage,
    AgentPersona,
    Conversation,
    ConversationState,
    OutcomeResult,
)

ROOT = Path(__file__).resolve().parents[1]


def payload(name: str) -> dict:
    with (ROOT / "examples" / "payloads" / "valid" / name).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def conversation(state: str = "active") -> Conversation:
    data = payload("conversation.json")
    data["state"] = state
    return Conversation.model_validate(data)


def persona() -> AgentPersona:
    return AgentPersona.model_validate(payload("agent_persona.json"))


def valid_output(decision: str = "continue") -> dict:
    return {
        "content": "Priya builds distributed systems.",
        "decision": decision,
        "factsExtracted": {"role": "backend"},
        "confidence": 0.9,
        "processingMs": 12,
        "reason": "Structured output is valid.",
    }


def test_runtime_validates_output_before_creating_message() -> None:
    conv = conversation()
    result = ReferenceRuntimeAdapter().process_turn_outputs(
        conv,
        [],
        conv.initiator_agent_id,
        [valid_output()],
        persona=persona(),
        now=datetime(2026, 6, 20, tzinfo=UTC),
    )

    assert result.message is not None
    assert result.message.turn == 1
    assert result.message.metadata.decision.value == "continue"
    assert result.transition.conversation.state == ConversationState.ACTIVE


def test_runtime_retries_invalid_output_then_accepts_valid_attempt() -> None:
    conv = conversation()
    result = ReferenceRuntimeAdapter(max_invalid_attempts=2).process_turn_outputs(
        conv,
        [],
        conv.initiator_agent_id,
        [
            {"content": "missing structured fields"},
            valid_output(),
        ],
        persona=persona(),
        now=datetime(2026, 6, 20, tzinfo=UTC),
    )

    assert result.message is not None
    assert result.transition.conversation.state == ConversationState.ACTIVE


def test_runtime_escalates_after_repeated_invalid_structured_output() -> None:
    conv = conversation()
    result = ReferenceRuntimeAdapter(max_invalid_attempts=2).process_turn_outputs(
        conv,
        [],
        conv.initiator_agent_id,
        [
            {"content": "", "decision": "continue", "confidence": 2},
            {"content": "", "decision": "constraint_hit", "confidence": 0.5},
        ],
        persona=persona(),
        now=datetime(2026, 6, 20, tzinfo=UTC),
    )

    assert result.message is None
    assert len(result.errors) == 2
    assert result.transition.conversation.state == ConversationState.RESOLVED
    assert result.transition.conversation.outcome is not None
    assert result.transition.conversation.outcome.result == OutcomeResult.ESCALATED


def test_runtime_escalates_disclosure_violation_without_persisting_message() -> None:
    conv = conversation()
    result = ReferenceRuntimeAdapter(max_invalid_attempts=1).process_turn_outputs(
        conv,
        [],
        conv.initiator_agent_id,
        [
            {
                **valid_output(),
                "content": "Priya requires at least 120000.",
            }
        ],
        persona=persona(),
        now=datetime(2026, 6, 20, tzinfo=UTC),
    )

    assert result.message is None
    assert result.transition.conversation.outcome is not None
    assert result.transition.conversation.outcome.result == OutcomeResult.ESCALATED


def test_runtime_expires_before_exceeding_max_turns() -> None:
    conv = conversation()
    messages = [
        AgentMessage.model_validate(
            {**payload("message.json"), "id": f"msg_{index}", "turn": index}
        )
        for index in range(1, conv.config.max_turns + 1)
    ]

    result = ReferenceRuntimeAdapter().process_turn_outputs(
        conv,
        messages,
        conv.initiator_agent_id,
        [valid_output()],
        persona=persona(),
        now=datetime(2026, 6, 20, tzinfo=UTC),
    )

    assert result.message is None
    assert result.transition.conversation.outcome is not None
    assert result.transition.conversation.outcome.result == OutcomeResult.EXPIRED
