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
        if decision.decision is RequirementCandidateStatus.REVIEWED:
            if not decision.scope_reviewed:
                raise ValueError("Requirement scope must be explicitly reviewed")
            if self.scopes.get(candidate.id) is None:
                raise ValueError("Requirement scope proposal must exist before review")

        self.reviews.add(
            candidate.id,
            decision.reviewer_reference,
            decision.scope_reviewed,
            datetime.now(UTC),
            decision.decision,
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
