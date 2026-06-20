from __future__ import annotations

from hiveprotocol.models import AgentPersona, GateDecision, GateDecisionValue


def validate_gate_decision(receiver: AgentPersona, decision: GateDecision) -> None:
    """Validate a gate decision against receiver-level protocol rules."""

    if receiver.id != decision.receiver_agent_id:
        raise ValueError("gate receiverAgentId does not match receiver persona")
    if receiver.status.value == "closed" and decision.decision != GateDecisionValue.DECLINE:
        raise ValueError("closed agents must decline new conversations")
    if (
        decision.intent not in receiver.preferences.open_to
        and decision.decision == GateDecisionValue.PASS
    ):
        raise ValueError("gate cannot pass an intent the receiver is not open to")
