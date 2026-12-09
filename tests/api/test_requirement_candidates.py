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


def test_get_requirement_candidate_scope_returns_normalized_scope(monkeypatch):
    from datetime import date

    from packages.domain.requirement.scope_candidates import RequirementScopeCandidate

    scope = RequirementScopeCandidate(
        "candidate-1",
        product_ids=("product-1",),
        hs_codes=(("HS2022", "1801"),),
        origin_country_codes=("NG",),
        destination_market_codes=("EU",),
        effective_from=date(2026, 1, 1),
        conditions=("certificate required",),
    )

    class Candidates:
        def __init__(self, session):
            pass

        def get(self, candidate_id):
            assert candidate_id == "candidate-1"
            return object()

    class Scopes:
        def __init__(self, session):
            pass

        def get(self, candidate_id):
            assert candidate_id == "candidate-1"
            return scope

    monkeypatch.setattr(api, "SqlAlchemyRequirementCandidateRepository", Candidates)
    monkeypatch.setattr(api, "SqlAlchemyRequirementScopeCandidateRepository", Scopes)

    response = api.get_requirement_candidate_scope("candidate-1", object())

    assert response.product_ids == ["product-1"]
    assert response.hs_codes == [("HS2022", "1801")]
    assert response.origin_country_codes == ["NG"]
    assert response.conditions == ["certificate required"]
    assert response.scope_is_general is False


def test_get_requirement_candidate_scope_returns_404_when_scope_missing(monkeypatch):
    class Candidates:
        def __init__(self, session):
            pass

        def get(self, candidate_id):
            return object()

    class Scopes:
        def __init__(self, session):
            pass

        def get(self, candidate_id):
            return None

    monkeypatch.setattr(api, "SqlAlchemyRequirementCandidateRepository", Candidates)
    monkeypatch.setattr(api, "SqlAlchemyRequirementScopeCandidateRepository", Scopes)

    with pytest.raises(HTTPException) as error:
        api.get_requirement_candidate_scope("candidate-1", object())

    assert error.value.status_code == 404


def test_list_requirement_candidate_reviews_returns_decision_history(monkeypatch):
    from datetime import UTC, datetime

    from packages.domain.requirement.candidates import (
        RequirementCandidateReview,
        RequirementCandidateStatus,
    )

    review = RequirementCandidateReview(
        "review-1",
        "candidate-1",
        "reviewer-1",
        True,
        datetime(2026, 12, 9, tzinfo=UTC),
        RequirementCandidateStatus.REVIEWED,
        True,
        True,
    )

    class Candidates:
        def __init__(self, session):
            pass

        def get(self, candidate_id):
            assert candidate_id == "candidate-1"
            return object()

    class Reviews:
        def __init__(self, session):
            pass

        def list_for_candidate(self, candidate_id, limit=None, offset=0):
            assert candidate_id == "candidate-1"
            assert limit == 1
            assert offset == 2
            return [review]

    monkeypatch.setattr(api, "SqlAlchemyRequirementCandidateRepository", Candidates)
    monkeypatch.setattr(api, "SqlAlchemyRequirementCandidateReviewRepository", Reviews)

    response = api.list_requirement_candidate_reviews(
        candidate_id="candidate-1",
        session=object(),
        limit=1,
        offset=2,
    )

    assert response[0].decision == "REVIEWED"
    assert response[0].scope_reviewed is True
    assert response[0].reviewer_reference == "reviewer-1"
    assert response[0].scope_is_general is True
    assert response[0].conditions_reviewed is True


def test_list_requirement_candidate_reviews_returns_404_for_unknown_candidate(monkeypatch):
    class Candidates:
        def __init__(self, session):
            pass

        def get(self, candidate_id):
            return None

    class Reviews:
        def __init__(self, session):
            raise AssertionError("Review repository should not be queried")

    monkeypatch.setattr(api, "SqlAlchemyRequirementCandidateRepository", Candidates)
    monkeypatch.setattr(api, "SqlAlchemyRequirementCandidateReviewRepository", Reviews)

    with pytest.raises(HTTPException) as error:
        api.list_requirement_candidate_reviews(
            candidate_id="missing-candidate",
            session=object(),
            limit=100,
            offset=0,
        )

    assert error.value.status_code == 404


def test_list_requirement_candidate_conditions_returns_structured_proposals(monkeypatch):
    from packages.domain.requirement.conditions import (
        RequirementConditionCandidate,
        RequirementConditionField,
        RequirementConditionOperator,
    )

    class Candidates:
        def __init__(self, session):
            pass

        def get(self, candidate_id):
            return object()

    class Conditions:
        def __init__(self, session):
            pass

        def list_for_candidate(self, candidate_id):
            assert candidate_id == "candidate-1"
            return [
                RequirementConditionCandidate(
                    candidate_id,
                    RequirementConditionField.CERTIFICATE_AVAILABLE,
                    RequirementConditionOperator.EQUALS,
                    "true",
                )
            ]

    monkeypatch.setattr(api, "SqlAlchemyRequirementCandidateRepository", Candidates)
    monkeypatch.setattr(api, "SqlAlchemyRequirementConditionCandidateRepository", Conditions)

    response = api.list_requirement_candidate_conditions("candidate-1", object())

    assert response[0].field == "CERTIFICATE_AVAILABLE"
    assert response[0].operator == "EQUALS"
    assert response[0].value == "true"


def test_list_requirement_candidate_conditions_returns_404_for_unknown_candidate(monkeypatch):
    class Candidates:
        def __init__(self, session):
            pass

        def get(self, candidate_id):
            return None

    class Conditions:
        def __init__(self, session):
            raise AssertionError("Condition repository should not be queried")

    monkeypatch.setattr(api, "SqlAlchemyRequirementCandidateRepository", Candidates)
    monkeypatch.setattr(api, "SqlAlchemyRequirementConditionCandidateRepository", Conditions)

    with pytest.raises(HTTPException) as error:
        api.list_requirement_candidate_conditions("missing-candidate", object())

    assert error.value.status_code == 404
