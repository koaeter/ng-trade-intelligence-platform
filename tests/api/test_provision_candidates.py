import pytest
from fastapi import HTTPException

import apps.api.provision_candidates as api
from packages.domain.source.models import Document
from packages.domain.source.provision_candidates import ProvisionCandidate


def test_list_provision_candidates_checks_document_and_paginates(monkeypatch):
    candidate = ProvisionCandidate(
        "candidate-1",
        "document-1",
        "artifact-1",
        "run-1:segment:0",
        "An exporter must obtain a certificate.",
        "page=4",
    )

    class Documents:
        def __init__(self, session):
            self.session = session

        def get(self, document_id):
            assert document_id == "document-1"
            return Document("document-1", "source-1", "Export guidance", "GUIDANCE")

    class Candidates:
        def __init__(self, session):
            self.session = session

        def list_for_document(self, document_id, limit=None, offset=0):
            assert document_id == "document-1"
            assert limit == 1
            assert offset == 2
            return [candidate]

    monkeypatch.setattr(api, "SqlAlchemyDocumentRepository", Documents)
    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateRepository", Candidates)

    response = api.list_provision_candidates(
        document_id="document-1",
        session=object(),
        limit=1,
        offset=2,
    )

    assert response[0].id == "candidate-1"
    assert response[0].artifact_id == "artifact-1"
    assert response[0].extraction_segment_id == "run-1:segment:0"
    assert response[0].candidate_type == "UNCLASSIFIED"
    assert response[0].status == "EXTRACTED"


def test_list_provision_candidates_returns_404_for_unknown_document(monkeypatch):
    class Documents:
        def __init__(self, session):
            self.session = session

        def get(self, document_id):
            return None

    class Candidates:
        def __init__(self, session):
            raise AssertionError("Candidate repository should not be queried")

    monkeypatch.setattr(api, "SqlAlchemyDocumentRepository", Documents)
    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateRepository", Candidates)

    with pytest.raises(HTTPException) as error:
        api.list_provision_candidates(
            document_id="missing-document",
            session=object(),
            limit=100,
            offset=0,
        )

    assert error.value.status_code == 404


def test_list_provision_candidate_reviews_returns_paginated_history(monkeypatch):
    from datetime import UTC, datetime

    review = type(
        "Review",
        (),
        {
            "id": "review-1",
            "candidate_id": "candidate-1",
            "reviewer_reference": "reviewer-1",
            "decision": type("Decision", (), {"value": "REVIEWED"})(),
            "reason": "Checked source wording",
            "reviewed_at": datetime(2026, 12, 9, tzinfo=UTC),
        },
    )()

    class Candidates:
        def __init__(self, session):
            pass

        def get(self, candidate_id):
            assert candidate_id == "candidate-1"
            return candidate()

    class Reviews:
        def __init__(self, session):
            pass

        def list_for_candidate(self, candidate_id, limit=None, offset=0):
            assert candidate_id == "candidate-1"
            assert limit == 1
            assert offset == 2
            return [review]

    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateRepository", Candidates)
    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateReviewRepository", Reviews)

    response = api.list_provision_candidate_reviews(
        candidate_id="candidate-1",
        session=object(),
        limit=1,
        offset=2,
    )

    assert response[0].id == "review-1"
    assert response[0].decision == "REVIEWED"
    assert response[0].reason == "Checked source wording"


def test_list_provision_candidate_reviews_returns_404_for_unknown_candidate(monkeypatch):
    class Candidates:
        def __init__(self, session):
            pass

        def get(self, candidate_id):
            return None

    class Reviews:
        def __init__(self, session):
            raise AssertionError("Review repository should not be queried")

    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateRepository", Candidates)
    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateReviewRepository", Reviews)

    with pytest.raises(HTTPException) as error:
        api.list_provision_candidate_reviews(
            candidate_id="missing-candidate",
            session=object(),
            limit=100,
            offset=0,
        )

    assert error.value.status_code == 404
