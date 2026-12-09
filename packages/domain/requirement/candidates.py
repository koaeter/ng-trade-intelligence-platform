from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class RequirementCandidateStatus(str, Enum):
    EXTRACTED = "EXTRACTED"
    REVIEWED = "REVIEWED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class RequirementCandidate:
    id: str
    provision_id: str
    document_id: str
    proposed_name: str
    text: str
    status: RequirementCandidateStatus = RequirementCandidateStatus.EXTRACTED


@dataclass(frozen=True)
class RequirementCandidateReview:
    id: str
    candidate_id: str
    reviewer_reference: str
    scope_reviewed: bool
    reviewed_at: datetime
    decision: RequirementCandidateStatus | None
    scope_is_general: bool | None = None
    conditions_reviewed: bool = False
