from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field

from hiveprotocol.models.base import ProtocolModel
from hiveprotocol.models.enums import (
    ConversationIntent,
    ConversationState,
    OutcomeResult,
    TurnDecision,
)


class MessageMetadata(ProtocolModel):
    intent: ConversationIntent
    decision: TurnDecision
    facts_extracted: dict[str, str] = Field(default_factory=dict, alias="factsExtracted")
    confidence: float = Field(ge=0, le=1)
    processing_ms: int = Field(default=0, alias="processingMs", ge=0)


class AgentMessage(ProtocolModel):
    id: str
    protocol_version: Literal["0.1"] = Field(default="0.1", alias="protocolVersion")
    conversation_id: str = Field(alias="conversationId")
    from_agent_id: str = Field(alias="fromAgentId")
    to_agent_id: str = Field(alias="toAgentId")
    turn: int = Field(ge=1)
    content: str
    metadata: MessageMetadata
    created_at: datetime = Field(alias="createdAt")


class ConversationConfig(ProtocolModel):
    max_turns: int = Field(default=10, alias="maxTurns", ge=1)
    stalled_after_seconds: int = Field(default=86_400, alias="stalledAfterSeconds", ge=1)
    expires_after_seconds: int = Field(default=259_200, alias="expiresAfterSeconds", ge=1)


class ConversationOutcome(ProtocolModel):
    result: OutcomeResult
    summary: str
    match_reasons: list[str] = Field(default_factory=list, alias="matchReasons")
    no_match_reasons: list[str] = Field(default_factory=list, alias="noMatchReasons")
    key_facts: dict[str, str] = Field(default_factory=dict, alias="keyFacts")
    recommended_action: str | None = Field(default=None, alias="recommendedAction")


class Conversation(ProtocolModel):
    id: str
    protocol_version: Literal["0.1"] = Field(default="0.1", alias="protocolVersion")
    initiator_agent_id: str = Field(alias="initiatorAgentId")
    responder_agent_id: str = Field(alias="responderAgentId")
    intent: ConversationIntent
    state: ConversationState
    config: ConversationConfig = Field(default_factory=ConversationConfig)
    pending_match_from_agent_ids: list[str] = Field(
        default_factory=list,
        alias="pendingMatchFromAgentIds",
    )
    outcome: ConversationOutcome | None = None
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
    resolved_at: datetime | None = Field(default=None, alias="resolvedAt")
