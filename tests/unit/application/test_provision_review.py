from packages.application.source.provision_review import (
    ProvisionReviewDecision,
    ProvisionReviewService,
)
from packages.domain.source.provision_candidates import (
    ProvisionCandidate,
    ProvisionCandidateStatus,
)


class Candidates:
    def __init__(self, candidate):
        self.candidate = candidate
        self.status = candidate.status

    def get(self, candidate_id):
        return self.candidate if candidate_id == self.candidate.id else None

    def set_status(self, candidate_id, status):
        from dataclasses import replace

        assert candidate_id == self.candidate.id
        self.status = status
        self.candidate = replace(self.candidate, status=status)


class Provisions:
    def __init__(self):
        self.items = []

    def add(self, provision):
        self.items.append(provision)


class Reviews:
    def __init__(self):
        self.items = []

    def add(self, *args):
        self.items.append(args)


def candidate():
    return ProvisionCandidate(
        id="candidate-1",
        document_id="doc-1",
        artifact_id="artifact-1",
        extraction_segment_id="artifact-1:segment:0",
        text="Certificate of origin is required.",
        locator="page=4",
    )


def test_accepted_candidate_becomes_provision():
    candidates = Candidates(candidate())
    provisions = Provisions()
    service = ProvisionReviewService(candidates, provisions, Reviews())

    provision = service.review(
        ProvisionReviewDecision(
            "candidate-1", "reviewer-1", ProvisionCandidateStatus.ACCEPTED,
            "DOCUMENT_REQUIREMENT",
        )
    )

    assert provision is not None
    assert provision.document_id == "doc-1"
    assert provision.candidate_id == "candidate-1"
    assert provision.locator == "page=4"
    assert candidates.status == ProvisionCandidateStatus.ACCEPTED


def test_rejected_candidate_does_not_become_provision():
    candidates = Candidates(candidate())
    provisions = Provisions()
    service = ProvisionReviewService(candidates, provisions, Reviews())

    provision = service.review(
        ProvisionReviewDecision(
            "candidate-1", "reviewer-1", ProvisionCandidateStatus.REJECTED,
            reason="Not a regulatory provision.",
        )
    )

    assert provision is None
    assert provisions.items == []
    assert candidates.status == ProvisionCandidateStatus.REJECTED


def test_accepted_candidate_rejects_unknown_provision_type():
    candidates = Candidates(candidate())
    provisions = Provisions()
    reviews = Reviews()
    service = ProvisionReviewService(candidates, provisions, reviews)

    try:
        service.review(
            ProvisionReviewDecision(
                "candidate-1", "reviewer-1", ProvisionCandidateStatus.ACCEPTED,
                "MADE_UP_TYPE",
            )
        )
        raise AssertionError("expected ValueError")
    except ValueError as exc:
        assert "controlled provision type" in str(exc)

    assert reviews.items == []
    assert provisions.items == []
    assert candidates.status == ProvisionCandidateStatus.EXTRACTED


class Documents:
    def get(self, key):
        from packages.domain.source.models import Document
        return Document("doc-1", "source-1", "Doc", "REGULATION")


class Sources:
    def __init__(self):
        from packages.domain.source.models import Source, SourceStatus
        self.value = Source(
            "source-1", "Source", "Authority", "GOV", "NG",
            "https://example.gov", SourceStatus.CANDIDATE,
        )
        self.updated = None
    def get(self, key):
        return self.value
    def update(self, value):
        self.updated = value


class CandidateRepo(Candidates):
    def list_for_document(self, key):
        return [self.candidate]


def test_terminal_candidate_review_advances_source_to_reviewed():
    candidates = CandidateRepo(candidate())
    sources = Sources()
    service = ProvisionReviewService(
        candidates, Provisions(), Reviews(), Documents(), sources
    )
    service.review(
        ProvisionReviewDecision(
            "candidate-1", "reviewer-1", ProvisionCandidateStatus.REJECTED,
            reason="Not a regulatory provision.",
        )
    )
    assert sources.updated.status.value == "REVIEWED"



def test_extracted_status_cannot_be_submitted_as_a_review_decision():
    candidates = Candidates(candidate())
    reviews = Reviews()
    service = ProvisionReviewService(candidates, Provisions(), reviews)

    try:
        service.review(
            ProvisionReviewDecision(
                "candidate-1", "reviewer-1", ProvisionCandidateStatus.EXTRACTED
            )
        )
        raise AssertionError("expected ValueError")
    except ValueError as exc:
        assert "Unsupported provision review decision" in str(exc)

    assert reviews.items == []
    assert candidates.status == ProvisionCandidateStatus.EXTRACTED
