from dataclasses import dataclass
from datetime import UTC, datetime

from packages.application.requirement.candidate_repositories import (
    RequirementCandidateRepository,
)
from packages.application.requirement.review_repositories import (
    RequirementCandidateReviewRepository,
)
from packages.application.requirement.scope_candidate_repositories import (
    RequirementScopeCandidateRepository,
)
from packages.domain.requirement.candidates import (
    RequirementCandidate,
    RequirementCandidateStatus,
)


@dataclass(frozen=True)
class RequirementCandidateReviewDecision:
    candidate_id: str
    reviewer_reference: str
    decision: RequirementCandidateStatus
    scope_reviewed: bool
    conditions_reviewed: bool = False


class ReviewRequirementCandidate:
    """Record preliminary human review without promoting a Requirement."""

    _ALLOWED_DECISIONS = frozenset(
        {
            RequirementCandidateStatus.REVIEWED,
            RequirementCandidateStatus.REJECTED,
        }
    )

    def __init__(
        self,
        candidates: RequirementCandidateRepository,
        scopes: RequirementScopeCandidateRepository,
        reviews: RequirementCandidateReviewRepository,
    ) -> None:
        self.candidates = candidates
        self.scopes = scopes
        self.reviews = reviews

    def review(
        self,
        decision: RequirementCandidateReviewDecision,
    ) -> RequirementCandidate:
        candidate = self.candidates.get(decision.candidate_id)
        if candidate is None:
            raise ValueError("Requirement candidate does not exist")
        if candidate.status not in {
            RequirementCandidateStatus.EXTRACTED,
            RequirementCandidateStatus.REVIEWED,
        }:
            raise ValueError("Requirement candidate is not reviewable")
        if not decision.reviewer_reference.strip():
            raise ValueError("Reviewer reference is required")
        if decision.decision not in self._ALLOWED_DECISIONS:
            raise ValueError("Unsupported preliminary review decision")
        reviewed_scope_is_general: bool | None = None
        if decision.scope_reviewed and decision.decision is RequirementCandidateStatus.REJECTED:
            scope = self.scopes.get(candidate.id)
            if scope is None:
                raise ValueError(
                    "Requirement scope proposal must exist when scope is marked reviewed"
                )
            reviewed_scope_is_general = scope.scope_is_general
        if decision.decision is RequirementCandidateStatus.REVIEWED:
            if not decision.conditions_reviewed:
                raise ValueError(
                    "Requirement conditions must be explicitly reviewed or confirmed absent"
                )
            if not decision.scope_reviewed:
                raise ValueError("Requirement scope must be explicitly reviewed")
            scope = self.scopes.get(candidate.id)
            if scope is None:
                raise ValueError("Requirement scope proposal must exist before review")
            has_specific_dimensions = any(
                (
                    scope.product_ids,
                    scope.hs_codes,
                    scope.origin_country_codes,
                    scope.destination_market_codes,
                )
            )
            if not scope.scope_is_general and not has_specific_dimensions:
                raise ValueError("Requirement scope is incomplete and cannot be reviewed")
            reviewed_scope_is_general = scope.scope_is_general

        self.reviews.add(
            candidate.id,
            decision.reviewer_reference,
            decision.scope_reviewed,
            datetime.now(UTC),
            decision.decision,
            reviewed_scope_is_general,
            decision.conditions_reviewed,
        )
        self.candidates.set_status(candidate.id, decision.decision)
        return RequirementCandidate(
            candidate.id,
            candidate.provision_id,
            candidate.document_id,
            candidate.proposed_name,
            candidate.text,
            decision.decision,
        )
