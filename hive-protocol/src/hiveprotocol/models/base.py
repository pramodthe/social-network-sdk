from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ProtocolModel(BaseModel):
    """Base model for protocol wire payloads."""

    model_config = ConfigDict(
        populate_by_name=True,
        extra="allow",
    )
