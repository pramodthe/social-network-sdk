from __future__ import annotations

from hiveprotocol.models import AgentPersona


def persona_to_embedding_text(persona: AgentPersona) -> str:
    """Build approved persona text suitable for embedding."""

    experience_text = ". ".join(
        f"{item.title} at {item.company}: {item.description or ''}".strip()
        for item in persona.profile.experience
    )
    skills = ", ".join(persona.profile.skills)
    parts = [
        persona.profile.headline,
        persona.profile.bio,
        f"Experience: {experience_text}" if experience_text else "",
        f"Skills: {skills}" if skills else "",
        f"Location: {persona.profile.location}" if persona.profile.location else "",
        f"Looking for: {persona.preferences.looking_for}",
        f"Open to: {', '.join(str(value.value) for value in persona.preferences.open_to)}",
    ]
    return "\n".join(part for part in parts if part)
