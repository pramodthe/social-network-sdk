from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from hiveprotocol.lifecycle import TransitionResult, apply_timeout
from hiveprotocol.models import Conversation, ConversationState


@dataclass
class PendingTurn:
    conversation_id: str
    expected_agent_id: str
    idempotency_key: str
    attempts: int = 0
    lease_until: datetime | None = None
    id: str = field(default_factory=lambda: str(uuid4()))


class InMemoryTurnWorker:
    """Reference durable-worker semantics without an external database.

    This is not production storage. It demonstrates the required protocol
    behavior: leases, retries, idempotency keys, and stale lease recovery.
    """

    def __init__(self, *, lease_seconds: int = 30, max_attempts: int = 3):
        self.lease_seconds = lease_seconds
        self.max_attempts = max_attempts
        self.pending: dict[str, PendingTurn] = {}
        self.idempotency_index: dict[str, str] = {}

    def enqueue(
        self,
        conversation_id: str,
        expected_agent_id: str,
        idempotency_key: str,
    ) -> PendingTurn:
        existing_id = self.idempotency_index.get(idempotency_key)
        if existing_id:
            return self.pending[existing_id]
        turn = PendingTurn(conversation_id, expected_agent_id, idempotency_key)
        self.pending[turn.id] = turn
        self.idempotency_index[idempotency_key] = turn.id
        return turn

    def claim(self, *, now: datetime | None = None) -> PendingTurn | None:
        now = now or datetime.now(UTC)
        for turn in self.pending.values():
            if turn.lease_until is None or turn.lease_until <= now:
                turn.attempts += 1
                turn.lease_until = now + timedelta(seconds=self.lease_seconds)
                return turn
        return None

    def complete(self, turn_id: str) -> None:
        turn = self.pending.pop(turn_id, None)
        if turn:
            self.idempotency_index.pop(turn.idempotency_key, None)

    def fail(self, turn_id: str) -> bool:
        turn = self.pending.get(turn_id)
        if not turn:
            return False
        turn.lease_until = None
        if turn.attempts >= self.max_attempts:
            self.complete(turn_id)
            return False
        return True


def scan_conversation_timeouts(
    conversations: Iterable[Conversation],
    *,
    now: datetime | None = None,
) -> list[TransitionResult]:
    """Return timeout transitions that should be persisted by a scheduler.

    Production storage owns loading and saving conversations. This helper keeps
    the protocol timing rule deterministic for reference implementations.
    """

    timestamp = now or datetime.now(UTC)
    if timestamp.tzinfo is None:
        raise ValueError("timeout scan timestamp must be timezone-aware")

    transitions: list[TransitionResult] = []
    for conversation in conversations:
        elapsed = (timestamp - conversation.updated_at).total_seconds()
        if (
            conversation.state in {ConversationState.ACTIVE, ConversationState.EVALUATING}
            and elapsed >= conversation.config.stalled_after_seconds
        ):
            transitions.append(apply_timeout(conversation, now=timestamp))
        elif (
            conversation.state == ConversationState.STALLED
            and elapsed >= conversation.config.expires_after_seconds
        ):
            transitions.append(apply_timeout(conversation, expired=True, now=timestamp))
    return transitions
