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
