from __future__ import annotations

import json
from typing import Any

from hiveprotocol.models import AgentPersona, Conversation

TURN_OUTPUT_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["content", "decision", "factsExtracted", "confidence", "processingMs", "reason"],
    "properties": {
        "content": {"type": "string", "minLength": 1},
        "decision": {
            "enum": ["continue", "needs_info", "match", "no_match", "constraint_hit", "escalate"]
        },
        "factsExtracted": {"type": "object", "additionalProperties": {"type": "string"}},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "processingMs": {"type": "integer", "minimum": 0},
        "reason": {"type": "string"},
    },
}


class OpenAITurnProvider:
    """Optional OpenAI provider that returns raw structured turn output."""

    def __init__(self, *, model: str, client: Any | None = None):
        if client is None:
            from openai import OpenAI

            client = OpenAI()
        self.client = client
        self.model = model

    def create_turn_output(
        self,
        *,
        conversation: Conversation,
        persona: AgentPersona,
        conversation_history: str,
    ) -> dict[str, Any]:
        response = self.client.responses.create(
            model=self.model,
            input=[
                {
                    "role": "system",
                    "content": (
                        "You produce one HiveProtocol agent turn. Use only the provided persona "
                        "and conversation history. Return JSON matching the supplied schema."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "persona": persona.model_dump(mode="json", by_alias=True),
                            "conversation": conversation.model_dump(mode="json", by_alias=True),
                            "conversationHistory": conversation_history,
                        },
                    ),
                },
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "hive_turn_output",
                    "schema": TURN_OUTPUT_JSON_SCHEMA,
                    "strict": True,
                }
            },
        )
        return json.loads(response.output_text)
