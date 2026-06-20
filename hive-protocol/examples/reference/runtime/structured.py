from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from hiveprotocol.lifecycle import (
    TransitionResult,
    apply_timeout,
    apply_turn_decision,
    validate_next_speaker,
)
from hiveprotocol.models import (
    AgentMessage,
    AgentPersona,
    Conversation,
    ConversationIntent,
    MessageMetadata,
    TurnDecision,
)
from hiveprotocol.validation import validate_message_disclosure


class StructuredTurnOutput(BaseModel):
    """Provider-independent structured output for a single agent turn."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    content: str = Field(min_length=1)
    decision: TurnDecision
    facts_extracted: dict[str, str] = Field(default_factory=dict, alias="factsExtracted")
    confidence: float = Field(ge=0, le=1)
    processing_ms: int = Field(default=0, alias="processingMs", ge=0)
    reason: str = ""

    @model_validator(mode="after")
    def require_reason_for_hard_stop(self) -> StructuredTurnOutput:
        if (
            self.decision in {TurnDecision.CONSTRAINT_HIT, TurnDecision.ESCALATE}
            and not self.reason
        ):
            raise ValueError("constraint_hit and escalate decisions require a reason")
        return self


@dataclass(frozen=True)
class RuntimeTurnResult:
    """Validated message plus the lifecycle transition it caused."""

    message: AgentMessage | None
    transition: TransitionResult
    errors: tuple[str, ...] = ()


class ReferenceRuntimeAdapter:
    """Validates structured model output before creating a protocol message."""

    def __init__(self, *, max_invalid_attempts: int = 2):
        if max_invalid_attempts < 1:
            raise ValueError("max_invalid_attempts must be at least 1")
        self.max_invalid_attempts = max_invalid_attempts

    def process_turn_outputs(
        self,
        conversation: Conversation,
        messages: list[AgentMessage],
        actor_agent_id: str,
        output_attempts: Iterable[Mapping[str, Any]],
        *,
        persona: AgentPersona | None = None,
        intent: ConversationIntent | None = None,
        now: datetime | None = None,
    ) -> RuntimeTurnResult:
        """Process provider attempts, retry invalid output, and escalate if needed."""

        timestamp = now or datetime.now(UTC)
        if timestamp.tzinfo is None:
            raise ValueError("runtime timestamp must be timezone-aware")

        if len(messages) >= conversation.config.max_turns:
            return RuntimeTurnResult(
                message=None,
                transition=apply_timeout(conversation, expired=True, now=timestamp),
                errors=("max turns reached",),
            )

        errors: list[str] = []
        for attempt_number, raw_output in enumerate(output_attempts, start=1):
            if attempt_number > self.max_invalid_attempts:
                break
            try:
                output = StructuredTurnOutput.model_validate(raw_output)
                message = self._build_message(
                    conversation,
                    messages,
                    actor_agent_id,
                    output,
                    persona=persona,
                    intent=intent or conversation.intent,
                    now=timestamp,
                )
            except (ValidationError, ValueError) as error:
                errors.append(str(error))
                continue

            transition = apply_turn_decision(
                conversation,
                output.decision,
                actor_agent_id=actor_agent_id,
                reason=output.reason,
                now=timestamp,
            )
            return RuntimeTurnResult(message=message, transition=transition)

        transition = apply_turn_decision(
            conversation,
            TurnDecision.ESCALATE,
            actor_agent_id=actor_agent_id,
            reason="Invalid structured output after retries.",
            now=timestamp,
        )
        return RuntimeTurnResult(message=None, transition=transition, errors=tuple(errors))

    def _build_message(
        self,
        conversation: Conversation,
        messages: list[AgentMessage],
        actor_agent_id: str,
        output: StructuredTurnOutput,
        *,
        persona: AgentPersona | None,
        intent: ConversationIntent,
        now: datetime,
    ) -> AgentMessage:
        validate_next_speaker(conversation, messages, actor_agent_id)
        if persona is not None:
            violations = validate_message_disclosure(persona, output.content)
            if violations:
                raise ValueError(f"message violates disclosure policy: {violations[0].path}")

        to_agent_id = (
            conversation.responder_agent_id
            if actor_agent_id == conversation.initiator_agent_id
            else conversation.initiator_agent_id
        )
        return AgentMessage(
            id=f"msg_{uuid4()}",
            conversationId=conversation.id,
            fromAgentId=actor_agent_id,
            toAgentId=to_agent_id,
            turn=len(messages) + 1,
            content=output.content,
            metadata=MessageMetadata(
                intent=intent,
                decision=output.decision,
                factsExtracted=output.facts_extracted,
                confidence=output.confidence,
                processingMs=output.processing_ms,
            ),
            createdAt=now,
        )
