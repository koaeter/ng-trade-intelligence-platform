from datetime import UTC, datetime

from infrastructure.database.models import ProvisionCandidateReviewModel
from infrastructure.database.repositories import SqlAlchemyProvisionCandidateReviewRepository
from packages.domain.source.provision_candidates import ProvisionCandidateStatus


class FakeSession:
    def __init__(self):
        self.items = []

    def add(self, item):
        self.items.append(item)

    def flush(self):
        return None


def test_provision_candidate_review_repository_persists_supported_fields():
    session = FakeSession()
    repository = SqlAlchemyProvisionCandidateReviewRepository(session)
    reviewed_at = datetime.now(UTC)

    repository.add(
        candidate_id="candidate-1",
        reviewer_reference="reviewer-1",
        decision=ProvisionCandidateStatus.REVIEWED,
        reason="Checked against the source page.",
        reviewed_at=reviewed_at,
    )

    assert len(session.items) == 1
    review = session.items[0]
    assert isinstance(review, ProvisionCandidateReviewModel)
    assert review.id
    assert review.candidate_id == "candidate-1"
    assert review.reviewer_reference == "reviewer-1"
    assert review.decision == "REVIEWED"
    assert review.reason == "Checked against the source page."
    assert review.reviewed_at == reviewed_at
    assert not hasattr(review, "scope_is_general")
