from dataclasses import dataclass
from datetime import date

from packages.application.requirement.candidate_repositories import (
    RequirementCandidateRepository,
)
from packages.application.requirement.scope_candidate_repositories import (
    RequirementScopeCandidateRepository,
)
from packages.application.requirement.scope_candidates import (
    RequirementScopeCandidateService,
)
from packages.domain.requirement.candidates import RequirementCandidateStatus
from packages.domain.requirement.scope_candidates import RequirementScopeCandidate


@dataclass(frozen=True)
class AttachRequirementScopeToCandidate:
    """Persist a normalized, reviewable scope proposal without approving it."""

    candidates: RequirementCandidateRepository
    scopes: RequirementScopeCandidateRepository
    scope_service: RequirementScopeCandidateService

    def execute(
        self,
        candidate_id: str,
        product_ids: tuple[str, ...] = (),
        hs_codes: tuple[tuple[str, str], ...] = (),
        origin_country_codes: tuple[str, ...] = (),
        destination_market_codes: tuple[str, ...] = (),
        effective_from: date | None = None,
        effective_to: date | None = None,
        conditions: tuple[str, ...] = (),
        scope_is_general: bool = False,
    ) -> RequirementScopeCandidate:
        candidate = self.candidates.get(candidate_id)
        if candidate is None:
            raise ValueError("Requirement candidate does not exist")

        if candidate.status not in {
            RequirementCandidateStatus.EXTRACTED,
            RequirementCandidateStatus.REVIEWED,
        }:
            raise ValueError("Terminal requirement candidates cannot receive new scope")

        proposed = self.scope_service.attach(
            candidate_id,
            product_ids=product_ids,
            hs_codes=hs_codes,
            origin_country_codes=origin_country_codes,
            destination_market_codes=destination_market_codes,
            effective_from=effective_from,
            effective_to=effective_to,
            conditions=conditions,
            scope_is_general=scope_is_general,
        )
        existing = self.scopes.get(candidate_id)
        if existing is not None:
            if existing != proposed:
                raise ValueError(
                    "Existing requirement scope conflicts with the proposed scope"
                )
            return existing

        self.scopes.add(proposed)
        return proposed
