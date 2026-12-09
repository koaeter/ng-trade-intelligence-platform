import pytest
from fastapi import HTTPException

import apps.api.requirement_candidates as api
from packages.domain.requirement.candidates import RequirementCandidate


def test_list_requirement_candidates_checks_provision_and_paginates(monkeypatch):
    candidate = RequirementCandidate(
        "candidate-1",
        "provision-1",
        "document-1",
        "Obtain a certificate",
        "An exporter must obtain a certificate.",
    )

    class Provisions:
        def __init__(self, session):
            pass

        def get(self, provision_id):
            assert provision_id == "provision-1"
            return object()

    class Candidates:
        def __init__(self, session):
            pass

        def list_for_provision(self, provision_id, limit=None, offset=0):
            assert provision_id == "provision-1"
            assert limit == 1
            assert offset == 2
            return [candidate]

    monkeypatch.setattr(api, "SqlAlchemyProvisionRepository", Provisions)
    monkeypatch.setattr(api, "SqlAlchemyRequirementCandidateRepository", Candidates)

    response = api.list_requirement_candidates(
        provision_id="provision-1",
        session=object(),
        limit=1,
        offset=2,
    )

    assert response[0].id == "candidate-1"
    assert response[0].document_id == "document-1"
    assert response[0].status == "EXTRACTED"


def test_list_requirement_candidates_returns_404_for_unknown_provision(monkeypatch):
    class Provisions:
        def __init__(self, session):
            pass

        def get(self, provision_id):
            return None

    class Candidates:
        def __init__(self, session):
            raise AssertionError("Candidate repository should not be queried")

    monkeypatch.setattr(api, "SqlAlchemyProvisionRepository", Provisions)
    monkeypatch.setattr(api, "SqlAlchemyRequirementCandidateRepository", Candidates)

    with pytest.raises(HTTPException) as error:
        api.list_requirement_candidates(
            provision_id="missing-provision",
            session=object(),
            limit=100,
            offset=0,
        )

    assert error.value.status_code == 404
