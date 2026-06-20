"""Discovery contract helpers."""

from hiveprotocol.discovery.compatibility import compatibility_score, hard_constraint_violations
from hiveprotocol.discovery.embedding import persona_to_embedding_text

__all__ = ["compatibility_score", "hard_constraint_violations", "persona_to_embedding_text"]
