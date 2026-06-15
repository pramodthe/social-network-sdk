from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from hiveprotocol.lifecycle import validate_next_speaker
from hiveprotocol.models import (
    AgentMessage,
    Conversation,
    ConversationIntent,
    MessageMetadata,
    TurnDecision,
)
from hiveprotocol.validation import validate_message_disclosure


@dataclass
class MockPeer:
    agent_id: str
    outputs: list[tuple[str, TurnDecision]]

    def next_output(self) -> tuple[str, TurnDecision]:
        if not self.outputs:
            raise RuntimeError("mock peer has no remaining outputs")
        return self.outputs.pop(0)


def run_mock_turn(
    conversation: Conversation,
    messages: list[AgentMessage],
    peer: MockPeer,
    *,
    intent: ConversationIntent,
    persona=None,
) -> AgentMessage:
    """Create one deterministic mock message after protocol checks."""

    validate_next_speaker(conversation, messages, peer.agent_id)
    content, decision = peer.next_output()
    if persona is not None:
        violations = validate_message_disclosure(persona, content)
        if violations:
            raise ValueError(f"message violates disclosure policy: {violations[0].path}")

    to_agent_id = (
        conversation.responder_agent_id
        if peer.agent_id == conversation.initiator_agent_id
        else conversation.initiator_agent_id
    )
    return AgentMessage(
        id=f"msg_{len(messages) + 1}",
        conversationId=conversation.id,
        fromAgentId=peer.agent_id,
        toAgentId=to_agent_id,
        turn=len(messages) + 1,
        content=content,
        metadata=MessageMetadata(
            intent=intent,
            decision=decision,
            factsExtracted={},
            confidence=1.0,
            processingMs=0,
        ),
        createdAt=datetime.now(timezone.utc),
    )
