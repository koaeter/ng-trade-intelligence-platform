from datetime import datetime
from typing import Protocol

from packages.domain.requirement.candidates import (
    RequirementCandidateReview,
    RequirementCandidateStatus,
)


class RequirementCandidateReviewRepository(Protocol):
    def add(
        self,
        candidate_id: str,
        reviewer_reference: str,
        scope_reviewed: bool,
        reviewed_at: datetime,
        decision: RequirementCandidateStatus,
        scope_is_general: bool | None,
        conditions_reviewed: bool,
    ) -> None: ...

    def get_latest_for_candidate(
        self, candidate_id: str
    ) -> RequirementCandidateReview | None: ...

    def list_for_candidate(
        self, candidate_id: str, limit: int | None = None, offset: int = 0
    ) -> list[RequirementCandidateReview]: ...
