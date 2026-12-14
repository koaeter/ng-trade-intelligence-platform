from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ProvisionCandidateStatus(str, Enum):  # noqa: UP042
    EXTRACTED = "EXTRACTED"
    REVIEWED = "REVIEWED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class ProvisionCandidate:
    id: str
    document_id: str
    artifact_id: str
    extraction_segment_id: str
    text: str
    locator: str
    candidate_type: str = "UNCLASSIFIED"
    status: ProvisionCandidateStatus = ProvisionCandidateStatus.EXTRACTED
    source_start: int | None = None
    source_end: int | None = None


@dataclass(frozen=True)
class ProvisionCandidateReview:
    id: str
    candidate_id: str
    reviewer_reference: str
    decision: ProvisionCandidateStatus
    reason: str | None
    reviewed_at: datetime
