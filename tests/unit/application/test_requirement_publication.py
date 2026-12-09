from datetime import UTC, date, datetime

import pytest

from packages.application.requirement.publication import (
    RequirementPublicationDecision,
    RequirementPublicationService,
)
from packages.domain.catalog.models import Product
from packages.domain.evidence.models import Evidence
from packages.domain.requirement.candidates import (
    RequirementCandidate,
    RequirementCandidateReview,
    RequirementCandidateStatus,
)
from packages.domain.requirement.scope_candidates import RequirementScopeCandidate


class CandidateRepo:
    def __init__(self, value):
        self.value = value
        self.status = value.status

    def get(self, key):
        return self.value if self.value.id == key else None

    def set_status(self, key, status):
        assert key == self.value.id
        self.status = status


class ScopeRepo:
    def __init__(self, value):
        self.value = value

    def get(self, key):
        return self.value if self.value.candidate_id == key else None


class ListRepo:
    def __init__(self, values=()):
        self.values = list(values)
        self.items = []

    def add(self, value):
        self.items.append(value)

    def get(self, key):
        return next(
            (item for item in self.values if getattr(item, "id", None) == key),
            None,
        )


class EvidenceRepo(ListRepo):
    pass


class ReviewRepo:
    def __init__(self, latest):
        self.latest = latest

    def get_latest_for_candidate(self, candidate_id):
        if self.latest is None or self.latest.candidate_id != candidate_id:
            return None
        return self.latest


def make_candidate(status=RequirementCandidateStatus.REVIEWED):
    return RequirementCandidate(
        "candidate-1",
        "provision-1",
        "doc-1",
        "Certificate",
        "Certificate required.",
        status,
    )


def make_review(
    scope_is_general=False,
    decision=RequirementCandidateStatus.REVIEWED,
    conditions_reviewed=True,
):
    return RequirementCandidateReview(
        "review-1",
        "candidate-1",
        "scope-reviewer",
        True,
        datetime(2026, 12, 9, tzinfo=UTC),
        decision,
        scope_is_general,
        conditions_reviewed,
    )


def make_evidence(
    evidence_id="e1",
    verified=True,
    document_id="doc-1",
    provision_id="provision-1",
):
    return Evidence(
        evidence_id,
        "REGULATORY_PROVISION",
        "source-1",
        "Section 4.2",
        "Certificate required.",
        verified,
        document_id,
        provision_id,
    )


def build_service(
    scope=None,
    candidate=None,
    latest_review=None,
    evidence_items=None,
):
    candidate_value = candidate or make_candidate()
    scope_value = scope or RequirementScopeCandidate(
        "candidate-1", product_ids=("p1",)
    )
    requirements = ListRepo()
    candidate_repo = CandidateRepo(candidate_value)
    service = RequirementPublicationService(
        candidate_repo,
        ScopeRepo(scope_value),
        requirements,
        ListRepo([Product("p1", "Cocoa")]),
        ListRepo(),
        ListRepo(),
        ListRepo(),
        EvidenceRepo(
            [make_evidence()] if evidence_items is None else evidence_items
        ),
        ReviewRepo(latest_review or make_review(scope_value.scope_is_general)),
    )
    return service, candidate_repo, requirements


def decision(
    scope_reviewed=True,
    general_scope_confirmed=False,
    evidence_ids=("e1",),
):
    return RequirementPublicationDecision(
        "candidate-1",
        "publisher-1",
        date(2026, 1, 1),
        None,
        evidence_ids,
        scope_reviewed=scope_reviewed,
        general_scope_confirmed=general_scope_confirmed,
    )


def test_publication_requires_explicit_scope_review_and_evidence():
    service, _, _ = build_service()

    with pytest.raises(ValueError, match="scope review"):
        service.publish(decision(scope_reviewed=False))


def test_publication_creates_specific_requirement_from_reviewed_candidate():
    service, candidates, requirements = build_service()

    result = service.publish(decision())

    assert result.name == "Certificate"
    assert result.products == frozenset({Product("p1", "Cocoa")})
    assert result.evidence_ids == ("e1",)
    assert result.scope_is_general is False
    assert candidates.status is RequirementCandidateStatus.ACCEPTED
    assert requirements.items == [result]


def test_publication_requires_candidate_to_be_reviewed():
    service, candidates, requirements = build_service(
        candidate=make_candidate(RequirementCandidateStatus.EXTRACTED)
    )

    with pytest.raises(ValueError, match="Only a REVIEWED"):
        service.publish(decision())

    assert candidates.status is RequirementCandidateStatus.EXTRACTED
    assert requirements.items == []


def test_publication_requires_latest_review_to_match_scope_classification():
    service, candidates, requirements = build_service(
        latest_review=make_review(scope_is_general=True)
    )

    with pytest.raises(ValueError, match="latest candidate review"):
        service.publish(decision())

    assert candidates.status is RequirementCandidateStatus.REVIEWED
    assert requirements.items == []


def test_empty_unclassified_scope_cannot_be_published():
    service, candidates, requirements = build_service(
        scope=RequirementScopeCandidate("candidate-1"),
        latest_review=make_review(scope_is_general=False),
    )

    with pytest.raises(ValueError, match="Incomplete scope"):
        service.publish(decision())

    assert candidates.status is RequirementCandidateStatus.REVIEWED
    assert requirements.items == []


def test_general_scope_requires_confirmation_and_is_carried_into_requirement():
    scope = RequirementScopeCandidate("candidate-1", scope_is_general=True)
    service, candidates, requirements = build_service(
        scope=scope,
        latest_review=make_review(scope_is_general=True),
    )

    with pytest.raises(ValueError, match="confirmation must match"):
        service.publish(decision())

    result = service.publish(decision(general_scope_confirmed=True))

    assert result.scope_is_general is True
    assert result.products == frozenset()
    assert candidates.status is RequirementCandidateStatus.ACCEPTED
    assert requirements.items == [result]


def test_publication_rejects_unverified_evidence():
    service, candidates, requirements = build_service(
        evidence_items=[make_evidence(verified=False)]
    )

    with pytest.raises(ValueError, match="must exist and be verified"):
        service.publish(decision())

    assert candidates.status is RequirementCandidateStatus.REVIEWED
    assert requirements.items == []


def test_publication_rejects_evidence_from_an_unrelated_document_and_provision():
    service, candidates, requirements = build_service(
        evidence_items=[
            make_evidence(document_id="other-doc", provision_id="other-provision")
        ]
    )

    with pytest.raises(ValueError, match="not linked to the candidate"):
        service.publish(decision())

    assert candidates.status is RequirementCandidateStatus.REVIEWED
    assert requirements.items == []


def test_publication_rejects_missing_evidence():
    service, candidates, requirements = build_service(evidence_items=[])

    with pytest.raises(ValueError, match="must exist and be verified"):
        service.publish(decision())

    assert candidates.status is RequirementCandidateStatus.REVIEWED
    assert requirements.items == []


def test_publication_rejects_unstructured_scope_conditions():
    scope = RequirementScopeCandidate(
        "candidate-1",
        product_ids=("p1",),
        conditions=("certificate must be issued before shipment",),
    )
    service, candidates, requirements = build_service(scope=scope)

    with pytest.raises(ValueError, match="Unstructured scope conditions"):
        service.publish(decision())

    assert candidates.status is RequirementCandidateStatus.REVIEWED
    assert requirements.items == []


def test_publication_rejects_duplicate_evidence_references():
    service, candidates, requirements = build_service()

    with pytest.raises(ValueError, match="must be unique"):
        service.publish(decision(evidence_ids=("e1", "e1")))

    assert candidates.status is RequirementCandidateStatus.REVIEWED
    assert requirements.items == []


def test_publication_requires_latest_condition_review():
    service, candidates, requirements = build_service(
        latest_review=make_review(conditions_reviewed=False)
    )

    with pytest.raises(ValueError, match="condition review"):
        service.publish(decision())

    assert candidates.status is RequirementCandidateStatus.REVIEWED
    assert requirements.items == []
