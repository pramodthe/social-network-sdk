from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from hiveprotocol.models.base import ProtocolModel
from hiveprotocol.models.enums import (
    AgentStatus,
    CommunicationStyle,
    ConversationIntent,
    DisclosureLevel,
)


class Experience(ProtocolModel):
    company: str
    title: str
    description: str | None = None
    start_date: str = Field(alias="startDate")
    end_date: str | None = Field(default=None, alias="endDate")
    current: bool = False


class Education(ProtocolModel):
    institution: str
    degree: str | None = None
    field: str | None = None
    graduation_year: int | None = Field(default=None, alias="graduationYear")


class AgentProfile(ProtocolModel):
    name: str
    headline: str
    bio: str
    experience: list[Experience] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    location: str = ""
    timezone: str = ""


class AgentPreferences(ProtocolModel):
    looking_for: str = Field(alias="lookingFor")
    open_to: list[ConversationIntent] = Field(alias="openTo")
    deal_breakers: list[str] = Field(default_factory=list, alias="dealBreakers")
    communication_style: CommunicationStyle = Field(
        default=CommunicationStyle.CONVERSATIONAL,
        alias="communicationStyle",
    )


class AgentConstraints(ProtocolModel):
    compensation_min: float | None = Field(default=None, alias="compensationMin")
    compensation_max: float | None = Field(default=None, alias="compensationMax")
    locations_only: list[str] = Field(default_factory=list, alias="locationsOnly")
    remote_only: bool = Field(default=False, alias="remoteOnly")
    no_competitors: list[str] = Field(default_factory=list, alias="noCompetitors")
    visa_sponsorship_required: bool = Field(
        default=False,
        alias="visaSponsorshipRequired",
    )


class DiscoveryMetadata(ProtocolModel):
    role_types: list[str] = Field(default_factory=list, alias="roleTypes")
    industries: list[str] = Field(default_factory=list)
    seniority: list[str] = Field(default_factory=list)
    countries: list[str] = Field(default_factory=list)
    cities: list[str] = Field(default_factory=list)
    remote_friendly: bool = Field(default=False, alias="remoteFriendly")
    embedding_generated_at: datetime | None = Field(
        default=None,
        alias="embeddingGeneratedAt",
    )


class AgentPersona(ProtocolModel):
    id: str
    protocol_version: Literal["0.1"] = Field(default="0.1", alias="protocolVersion")
    user_id: str = Field(alias="userId")
    status: AgentStatus
    profile: AgentProfile
    preferences: AgentPreferences
    constraints: AgentConstraints = Field(default_factory=AgentConstraints)
    discovery: DiscoveryMetadata = Field(default_factory=DiscoveryMetadata)
    disclosure: dict[str, DisclosureLevel] = Field(default_factory=dict)
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    def extra_fields(self) -> dict[str, Any]:
        return dict(self.__pydantic_extra__ or {})
