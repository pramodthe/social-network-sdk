from __future__ import annotations

from hiveprotocol.models import AgentPersona, DiscoveryRequest


def compatibility_score(request: DiscoveryRequest, candidate: AgentPersona) -> float:
    """Return a simple deterministic compatibility score for contract tests.

    Production implementations can rank differently, but they should still
    reject closed agents and obvious structured-filter mismatches.
    """

    if candidate.status.value == "closed":
        return 0.0

    score = 1.0
    filters = request.filters

    if filters.role_types and not set(filters.role_types).intersection(
        candidate.discovery.role_types
    ):
        score -= 0.25
    if filters.industries and not set(filters.industries).intersection(
        candidate.discovery.industries
    ):
        score -= 0.25
    if filters.seniority and not set(filters.seniority).intersection(candidate.discovery.seniority):
        score -= 0.2

    location = filters.location
    if location:
        country_mismatch = (
            location.country and location.country not in candidate.discovery.countries
        )
        city_mismatch = location.city and location.city not in candidate.discovery.cities
        remote_ok = location.include_remote and candidate.discovery.remote_friendly
        if (country_mismatch or city_mismatch) and not remote_ok:
            score -= 0.3

    return max(0.0, round(score, 4))


def hard_constraint_violations(
    persona: AgentPersona,
    *,
    compensation: float | None = None,
    location: str | None = None,
    remote: bool | None = None,
    company: str | None = None,
    visa_sponsorship: bool | None = None,
) -> list[str]:
    """Return hard-constraint violation codes without disclosing sensitive values."""

    constraints = persona.constraints
    violations: list[str] = []

    if constraints.compensation_min is not None and compensation is not None:
        if compensation < constraints.compensation_min:
            violations.append("compensation_below_minimum")
    if constraints.compensation_max is not None and compensation is not None:
        if compensation > constraints.compensation_max:
            violations.append("compensation_above_maximum")
    if constraints.remote_only and remote is False:
        violations.append("remote_required")
    if (
        constraints.locations_only
        and location is not None
        and location not in constraints.locations_only
    ):
        if not (remote is True and persona.discovery.remote_friendly):
            violations.append("location_not_allowed")
    if company is not None and company in constraints.no_competitors:
        violations.append("blocked_competitor")
    if constraints.visa_sponsorship_required and visa_sponsorship is False:
        violations.append("visa_sponsorship_required")

    return violations
