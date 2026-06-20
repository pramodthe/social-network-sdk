from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from hiveprotocol.models.agent import AgentPersona
from hiveprotocol.models.enums import DisclosureLevel


@dataclass(frozen=True)
class DisclosureViolation:
    path: str
    level: DisclosureLevel
    value: str


def disclosure_for_path(persona: AgentPersona, path: str) -> DisclosureLevel:
    """Return the disclosure level for a persona field path."""

    override = persona.disclosure.get(path)
    if override is not None:
        return DisclosureLevel(override)

    if path.startswith("profile."):
        return DisclosureLevel.SHARE
    if path == "preferences.lookingFor":
        return DisclosureLevel.SHARE
    if path == "preferences.openTo":
        return DisclosureLevel.MATCH
    if path.startswith("preferences.dealBreakers"):
        return DisclosureLevel.SHARE
    if path.startswith("constraints."):
        return DisclosureLevel.MATCH
    if path.startswith("discovery."):
        return DisclosureLevel.MATCH
    if path.startswith("contact."):
        return DisclosureLevel.ON_APPROVAL
    return DisclosureLevel.PRIVATE


def validate_message_disclosure(
    persona: AgentPersona,
    content: str,
    *,
    after_human_approval: bool = False,
) -> list[DisclosureViolation]:
    """Detect direct disclosure of fields that cannot be sent in message content.

    This is intentionally conservative and exact-value based. It is useful for
    conformance and guardrail tests, but semantic leakage still needs runtime
    review or stronger implementation-specific checks.
    """

    violations: list[DisclosureViolation] = []
    for path, value in _iter_persona_values(persona):
        level = disclosure_for_path(persona, path)
        if _can_reveal(level, after_human_approval=after_human_approval):
            continue
        for text in _string_values(value):
            if len(text) >= 3 and text in content:
                violations.append(DisclosureViolation(path=path, level=level, value=text))
    return violations


def _can_reveal(level: DisclosureLevel, *, after_human_approval: bool) -> bool:
    if level == DisclosureLevel.SHARE:
        return True
    if level == DisclosureLevel.ON_APPROVAL and after_human_approval:
        return True
    return False


def _iter_persona_values(persona: AgentPersona) -> Iterable[tuple[str, Any]]:
    yield from _flatten("profile", persona.profile.model_dump(by_alias=True))
    yield from _flatten("preferences", persona.preferences.model_dump(by_alias=True))
    yield from _flatten("constraints", persona.constraints.model_dump(by_alias=True))
    yield from _flatten("discovery", persona.discovery.model_dump(by_alias=True))
    for key, value in persona.extra_fields().items():
        yield from _flatten(key, value)


def _flatten(prefix: str, value: Any) -> Iterable[tuple[str, Any]]:
    if isinstance(value, dict):
        for key, nested in value.items():
            yield from _flatten(f"{prefix}.{key}", nested)
    elif isinstance(value, list):
        for index, nested in enumerate(value):
            yield from _flatten(f"{prefix}.{index}", nested)
    else:
        yield prefix, value


def _string_values(value: Any) -> Iterable[str]:
    if value is None or isinstance(value, bool):
        return []
    if isinstance(value, (int, float)):
        return [str(int(value)) if float(value).is_integer() else str(value)]
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    return [str(value)]
