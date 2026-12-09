import pytest

from packages.application.requirement.review_candidate import (
    RequirementCandidateReviewDecision,
    ReviewRequirementCandidate,
)
from packages.domain.requirement.candidates import (
    RequirementCandidate,
    RequirementCandidateStatus,
)
from packages.domain.requirement.scope_candidates import RequirementScopeCandidate


class Candidates:
    def __init__(self, candidate):
        self.item = candidate

    def get(self, candidate_id):
        return self.item if self.item.id == candidate_id else None

    def set_status(self, candidate_id, status):
        assert candidate_id == self.item.id
        self.item = RequirementCandidate(
            self.item.id,
            self.item.provision_id,
            self.item.document_id,
            self.item.proposed_name,
            self.item.text,
            status,
        )


class Scopes:
    def __init__(self, scope=None):
        self.scope = scope

    def get(self, candidate_id):
        if self.scope is None or self.scope.candidate_id != candidate_id:
            return None
        return self.scope


class Reviews:
    def __init__(self):
        self.items = []

    def add(self, *args):
        self.items.append(args)


def candidate(status=RequirementCandidateStatus.EXTRACTED):
    return RequirementCandidate(
        "candidate-1",
        "provision-1",
        "document-1",
        "Export certificate",
        "An exporter must obtain a certificate.",
        status,
    )


def decision(
    status=RequirementCandidateStatus.REVIEWED,
    scope_reviewed=True,
    conditions_reviewed=True,
):
    return RequirementCandidateReviewDecision(
        "candidate-1",
        "reviewer-1",
        status,
        scope_reviewed,
        conditions_reviewed,
    )


def service(candidate_value=None, scope=None):
    candidates = Candidates(candidate_value or candidate())
    reviews = Reviews()
    workflow = ReviewRequirementCandidate(candidates, Scopes(scope), reviews)
    return workflow, candidates, reviews


def test_requirement_candidate_review_records_scope_review_and_status():
    scope = RequirementScopeCandidate("candidate-1", scope_is_general=True)
    workflow, candidates, reviews = service(scope=scope)

    result = workflow.review(decision())

    assert result.status is RequirementCandidateStatus.REVIEWED
    assert candidates.item.status is RequirementCandidateStatus.REVIEWED
    assert len(reviews.items) == 1
    assert reviews.items[0][0:3] == (
        "candidate-1",
        "reviewer-1",
        True,
    )
    assert reviews.items[0][4] is RequirementCandidateStatus.REVIEWED
    assert reviews.items[0][5] is True


def test_requirement_candidate_review_requires_existing_scope_proposal():
    workflow, candidates, reviews = service()

    with pytest.raises(ValueError, match="scope proposal must exist"):
        workflow.review(decision())

    assert candidates.item.status is RequirementCandidateStatus.EXTRACTED
    assert reviews.items == []


def test_requirement_candidate_review_requires_scope_review_confirmation():
    workflow, candidates, reviews = service(
        scope=RequirementScopeCandidate("candidate-1", scope_is_general=True)
    )

    with pytest.raises(ValueError, match="explicitly reviewed"):
        workflow.review(decision(scope_reviewed=False))

    assert candidates.item.status is RequirementCandidateStatus.EXTRACTED
    assert reviews.items == []


def test_rejection_can_be_recorded_without_scope_proposal():
    workflow, candidates, reviews = service()

    result = workflow.review(
        decision(RequirementCandidateStatus.REJECTED, scope_reviewed=False)
    )

    assert result.status is RequirementCandidateStatus.REJECTED
    assert candidates.item.status is RequirementCandidateStatus.REJECTED
    assert reviews.items[0][2] is False


def test_accepted_status_is_reserved_for_requirement_promotion():
    workflow, candidates, reviews = service(
        scope=RequirementScopeCandidate("candidate-1")
    )

    with pytest.raises(ValueError, match="Unsupported"):
        workflow.review(decision(RequirementCandidateStatus.ACCEPTED))

    assert candidates.item.status is RequirementCandidateStatus.EXTRACTED
    assert reviews.items == []


def test_terminal_candidate_cannot_be_reviewed_again():
    workflow, candidates, reviews = service(
        candidate(RequirementCandidateStatus.REJECTED)
    )

    with pytest.raises(ValueError, match="not reviewable"):
        workflow.review(decision())

    assert reviews.items == []


def test_reviewer_reference_is_required():
    workflow, candidates, reviews = service(
        scope=RequirementScopeCandidate("candidate-1")
    )
    invalid = RequirementCandidateReviewDecision(
        "candidate-1",
        " ",
        RequirementCandidateStatus.REVIEWED,
        True,
    )

    with pytest.raises(ValueError, match="Reviewer reference"):
        workflow.review(invalid)

    assert reviews.items == []


def test_review_blocks_legacy_empty_scope_without_explicit_general_declaration():
    workflow, candidates, reviews = service(
        scope=RequirementScopeCandidate("candidate-1")
    )

    with pytest.raises(ValueError, match="incomplete"):
        workflow.review(decision())

    assert candidates.item.status is RequirementCandidateStatus.EXTRACTED
    assert reviews.items == []


def test_rejection_cannot_claim_scope_review_without_a_scope_proposal():
    workflow, candidates, reviews = service()

    with pytest.raises(ValueError, match="must exist when scope is marked reviewed"):
        workflow.review(
            decision(RequirementCandidateStatus.REJECTED, scope_reviewed=True)
        )

    assert candidates.item.status is RequirementCandidateStatus.EXTRACTED
    assert reviews.items == []


def test_requirement_candidate_review_requires_explicit_condition_review():
    workflow, candidates, reviews = service(
        scope=RequirementScopeCandidate("candidate-1", scope_is_general=True)
    )

    with pytest.raises(ValueError, match="conditions must be explicitly reviewed"):
        workflow.review(decision(conditions_reviewed=False))

    assert candidates.item.status is RequirementCandidateStatus.EXTRACTED
    assert reviews.items == []
