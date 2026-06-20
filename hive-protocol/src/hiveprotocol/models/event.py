from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from hiveprotocol.models.base import ProtocolModel

HiveEventType = Literal[
    "conversation.match",
    "conversation.no_match",
    "conversation.stalled",
    "conversation.expired",
    "conversation.escalated",
    "gate.held",
    "gate.blocked",
    "discovery.completed",
]


class HiveEvent(ProtocolModel):
    id: str
    protocol_version: Literal["0.1"] = Field(default="0.1", alias="protocolVersion")
    type: HiveEventType
    agent_id: str = Field(alias="agentId")
    conversation_id: str | None = Field(default=None, alias="conversationId")
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(alias="createdAt")
