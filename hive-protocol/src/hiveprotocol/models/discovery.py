from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from hiveprotocol.models.base import ProtocolModel
from hiveprotocol.models.enums import AgentStatus, ConversationIntent


class DiscoveryScope(ProtocolModel):
    type: Literal["global", "event", "network"]
    event_id: str | None = Field(default=None, alias="eventId")
    depth: int | None = None

    @model_validator(mode="after")
    def validate_scope(self) -> DiscoveryScope:
        if self.type == "event" and not self.event_id:
            raise ValueError("event scope requires eventId")
        if self.type == "network" and self.depth not in {1, 2}:
            raise ValueError("network scope depth must be 1 or 2")
        if self.type == "global" and (self.event_id is not None or self.depth is not None):
            raise ValueError("global scope cannot include eventId or depth")
        return self


class DiscoveryLocationFilter(ProtocolModel):
    city: str | None = None
    region: str | None = None
    country: str | None = None
    include_remote: bool = Field(default=False, alias="includeRemote")
    timezone: str | None = None
    timezone_tolerance_hours: int | None = Field(
        default=None,
        alias="timezoneToleranceHours",
        ge=0,
    )


class DiscoveryFilters(ProtocolModel):
    location: DiscoveryLocationFilter | None = None
    role_types: list[str] = Field(default_factory=list, alias="roleTypes")
    industries: list[str] = Field(default_factory=list)
    seniority: list[str] = Field(default_factory=list)
    status_in: list[AgentStatus] = Field(
        default_factory=lambda: [AgentStatus.ACTIVE, AgentStatus.PASSIVE],
        alias="statusIn",
    )

    @model_validator(mode="after")
    def reject_closed_status(self) -> DiscoveryFilters:
        if AgentStatus.CLOSED in self.status_in or "closed" in self.status_in:
            raise ValueError("discovery filters must not include closed agents")
        return self


class DiscoveryRequest(ProtocolModel):
    requesting_agent_id: str = Field(alias="requestingAgentId")
    intent: ConversationIntent
    query: str
    scope: DiscoveryScope
    filters: DiscoveryFilters = Field(default_factory=DiscoveryFilters)
    limit: int = Field(default=20, ge=1)
    cursor: str | None = None
    exclude_agent_ids: list[str] = Field(default_factory=list, alias="excludeAgentIds")
    min_compatibility: float = Field(default=0.0, alias="minCompatibility", ge=0, le=1)


class RankedAgent(ProtocolModel):
    agent_id: str = Field(alias="agentId")
    relevance_score: float = Field(alias="relevanceScore", ge=0, le=1)
    compatibility_score: float = Field(alias="compatibilityScore", ge=0, le=1)
    match_reasons: list[str] = Field(default_factory=list, alias="matchReasons")


class DiscoveryResult(ProtocolModel):
    results: list[RankedAgent]
    total_searched: int = Field(alias="totalSearched", ge=0)
    processing_ms: int = Field(alias="processingMs", ge=0)
    next_cursor: str | None = Field(default=None, alias="nextCursor")
