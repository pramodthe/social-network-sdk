from __future__ import annotations

from pydantic import Field

from hiveprotocol.models.base import ProtocolModel
from hiveprotocol.models.enums import ConversationIntent, GateDecisionValue


class GateDecision(ProtocolModel):
    receiver_agent_id: str = Field(alias="receiverAgentId")
    sender_agent_id: str = Field(alias="senderAgentId")
    intent: ConversationIntent
    first_message: str = Field(alias="firstMessage")
    decision: GateDecisionValue
    reason: str
    sender_notification: str | None = Field(default=None, alias="senderNotification")
    flag_sender: bool = Field(default=False, alias="flagSender")
    confidence: float = Field(default=1.0, ge=0, le=1)
