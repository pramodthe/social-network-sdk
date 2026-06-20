from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import Field

from examples.reference.runtime import ReferenceRuntimeAdapter
from hiveprotocol.discovery import compatibility_score
from hiveprotocol.gate import validate_gate_decision
from hiveprotocol.lifecycle import apply_gate_decision, apply_held_review
from hiveprotocol.models import (
    AgentConstraints,
    AgentMessage,
    AgentPersona,
    AgentPreferences,
    AgentProfile,
    AgentStatus,
    Conversation,
    ConversationConfig,
    ConversationIntent,
    ConversationState,
    DiscoveryMetadata,
    DiscoveryRequest,
    DiscoveryResult,
    GateDecision,
    GateDecisionValue,
    HiveEvent,
    RankedAgent,
)
from hiveprotocol.models.base import ProtocolModel


class AgentCreateRequest(ProtocolModel):
    user_id: str = Field(alias="userId")
    status: AgentStatus = AgentStatus.PASSIVE
    profile: AgentProfile
    preferences: AgentPreferences
    constraints: AgentConstraints = Field(default_factory=AgentConstraints)
    discovery: DiscoveryMetadata = Field(default_factory=DiscoveryMetadata)
    disclosure: dict[str, Any] = Field(default_factory=dict)


class ConversationCreateRequest(ProtocolModel):
    initiator_agent_id: str = Field(alias="initiatorAgentId")
    responder_agent_id: str = Field(alias="responderAgentId")
    intent: ConversationIntent
    first_message: str = Field(alias="firstMessage")
    config: ConversationConfig = Field(default_factory=ConversationConfig)


class TurnRequest(ProtocolModel):
    actor_agent_id: str = Field(alias="actorAgentId")
    output_attempts: list[dict[str, Any]] = Field(alias="outputAttempts")


class InMemoryProtocolStore:
    def __init__(self) -> None:
        self.agents: dict[str, AgentPersona] = {}
        self.conversations: dict[str, Conversation] = {}
        self.messages: dict[str, list[AgentMessage]] = {}
        self.events: list[HiveEvent] = []


def create_app(store: InMemoryProtocolStore | None = None) -> FastAPI:
    store = store or InMemoryProtocolStore()
    runtime = ReferenceRuntimeAdapter()
    app = FastAPI(title="HiveProtocol Reference API", version="0.1.0")

    @app.post("/agents")
    def create_agent(request: AgentCreateRequest) -> dict[str, Any]:
        now = datetime.now(UTC)
        agent = AgentPersona(
            id=f"agent_{uuid4()}",
            userId=request.user_id,
            status=request.status,
            profile=request.profile,
            preferences=request.preferences,
            constraints=request.constraints,
            discovery=request.discovery,
            disclosure=request.disclosure,
            createdAt=now,
            updatedAt=now,
        )
        store.agents[agent.id] = agent
        return _dump(agent)

    @app.get("/agents/{agent_id}")
    def get_agent(agent_id: str) -> dict[str, Any]:
        return _dump(_get_agent(store, agent_id))

    @app.patch("/agents/{agent_id}")
    def update_agent(agent_id: str, patch: dict[str, Any]) -> dict[str, Any]:
        current = _get_agent(store, agent_id).model_dump(mode="json", by_alias=True)
        merged = _deep_merge(current, patch)
        merged["updatedAt"] = datetime.now(UTC).isoformat().replace("+00:00", "Z")
        agent = AgentPersona.model_validate(merged)
        store.agents[agent_id] = agent
        return _dump(agent)

    @app.post("/discovery")
    def run_discovery(request: DiscoveryRequest) -> dict[str, Any]:
        started = datetime.now(UTC)
        ranked: list[RankedAgent] = []
        excluded = set(request.exclude_agent_ids)
        for agent in store.agents.values():
            if agent.id == request.requesting_agent_id or agent.id in excluded:
                continue
            if agent.status not in request.filters.status_in:
                continue
            score = compatibility_score(request, agent)
            if score < request.min_compatibility:
                continue
            ranked.append(
                RankedAgent(
                    agentId=agent.id,
                    relevanceScore=score,
                    compatibilityScore=score,
                    matchReasons=["Structured filters compatible"],
                )
            )
        ranked.sort(key=lambda item: item.compatibility_score, reverse=True)
        elapsed_ms = int((datetime.now(UTC) - started).total_seconds() * 1000)
        result = DiscoveryResult(
            results=ranked[: request.limit],
            totalSearched=len(store.agents),
            processingMs=elapsed_ms,
            nextCursor=None,
        )
        return _dump(result)

    @app.post("/conversations")
    def create_conversation(request: ConversationCreateRequest) -> dict[str, Any]:
        initiator = _get_agent(store, request.initiator_agent_id)
        responder = _get_agent(store, request.responder_agent_id)
        now = datetime.now(UTC)
        conversation = Conversation(
            id=f"conv_{uuid4()}",
            initiatorAgentId=initiator.id,
            responderAgentId=responder.id,
            intent=request.intent,
            state=ConversationState.INITIATED,
            config=request.config,
            createdAt=now,
            updatedAt=now,
        )

        gate_value = _auto_gate_decision(responder, request.intent)
        gate = GateDecision(
            receiverAgentId=responder.id,
            senderAgentId=initiator.id,
            intent=request.intent,
            firstMessage=request.first_message,
            decision=gate_value,
            reason="Reference gate decision.",
            flagSender=False,
            confidence=1.0,
        )
        if gate_value == GateDecisionValue.PASS:
            validate_gate_decision(responder, gate)

        transition = apply_gate_decision(conversation, gate.decision, reason=gate.reason, now=now)
        store.conversations[conversation.id] = transition.conversation
        store.messages[conversation.id] = []
        _emit_transition_event(store, transition.conversation, transition.event_type, now=now)
        return {
            "conversation": _dump(transition.conversation),
            "gateDecision": gate.decision.value,
            "gateReason": gate.reason,
        }

    @app.get("/conversations/{conversation_id}")
    def get_conversation(conversation_id: str) -> dict[str, Any]:
        conversation = _get_conversation(store, conversation_id)
        return {
            "conversation": _dump(conversation),
            "messages": [_dump(message) for message in store.messages.get(conversation_id, [])],
        }

    @app.post("/conversations/{conversation_id}/gate/approve")
    def approve_gate(conversation_id: str) -> dict[str, Any]:
        conversation = _get_conversation(store, conversation_id)
        transition = apply_held_review(conversation, approved=True, now=datetime.now(UTC))
        store.conversations[conversation_id] = transition.conversation
        return _dump(transition.conversation)

    @app.post("/conversations/{conversation_id}/gate/decline")
    def decline_gate(conversation_id: str, block_sender: bool = False) -> dict[str, Any]:
        conversation = _get_conversation(store, conversation_id)
        now = datetime.now(UTC)
        transition = apply_held_review(
            conversation,
            approved=False,
            block_sender=block_sender,
            reason="Declined by human reviewer.",
            now=now,
        )
        store.conversations[conversation_id] = transition.conversation
        _emit_transition_event(store, transition.conversation, transition.event_type, now=now)
        return _dump(transition.conversation)

    @app.post("/conversations/{conversation_id}/turns")
    def process_turn(conversation_id: str, request: TurnRequest) -> dict[str, Any]:
        conversation = _get_conversation(store, conversation_id)
        actor = _get_agent(store, request.actor_agent_id)
        messages = store.messages.setdefault(conversation_id, [])
        result = runtime.process_turn_outputs(
            conversation,
            messages,
            request.actor_agent_id,
            request.output_attempts,
            persona=actor,
            now=datetime.now(UTC),
        )
        if result.message is not None:
            messages.append(result.message)
        store.conversations[conversation_id] = result.transition.conversation
        _emit_transition_event(
            store,
            result.transition.conversation,
            result.transition.event_type,
            now=datetime.now(UTC),
        )
        return {
            "message": _dump(result.message) if result.message else None,
            "conversation": _dump(result.transition.conversation),
            "errors": list(result.errors),
        }

    @app.get("/events")
    def list_events(agent_id: str | None = None) -> list[dict[str, Any]]:
        events = store.events
        if agent_id is not None:
            events = [event for event in events if event.agent_id == agent_id]
        return [_dump(event) for event in events]

    return app


app = create_app()


def _get_agent(store: InMemoryProtocolStore, agent_id: str) -> AgentPersona:
    agent = store.agents.get(agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="agent not found")
    return agent


def _get_conversation(store: InMemoryProtocolStore, conversation_id: str) -> Conversation:
    conversation = store.conversations.get(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="conversation not found")
    return conversation


def _auto_gate_decision(
    responder: AgentPersona,
    intent: ConversationIntent,
) -> GateDecisionValue:
    if responder.status == AgentStatus.CLOSED:
        return GateDecisionValue.DECLINE
    if intent not in responder.preferences.open_to:
        return GateDecisionValue.HOLD
    return GateDecisionValue.PASS


def _emit_transition_event(
    store: InMemoryProtocolStore,
    conversation: Conversation,
    event_type: str | None,
    *,
    now: datetime,
) -> None:
    if event_type is None:
        return
    store.events.append(
        HiveEvent(
            id=f"evt_{uuid4()}",
            type=event_type,
            agentId=conversation.responder_agent_id,
            conversationId=conversation.id,
            payload={},
            createdAt=now,
        )
    )


def _deep_merge(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _dump(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json", by_alias=True)
    return value
