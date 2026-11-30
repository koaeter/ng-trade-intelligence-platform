from datetime import date
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import apps.api.requirements as api


def test_get_requirement_returns_structured_scope_and_evidence(monkeypatch) -> None:
    requirement = SimpleNamespace(
        id="requirement-1",
        name="Cocoa export checklist",
        effective_from=date(2026, 1, 1),
        effective_to=None,
        products={
            SimpleNamespace(id="cocoa-b", name="Cocoa B"),
            SimpleNamespace(id="cocoa-a", name="Cocoa A"),
        },
        hs_codes={
            SimpleNamespace(version_id="HS2022", code="1801", description="Cocoa beans"),
        },
        origin_countries={SimpleNamespace(code="NG", name="Nigeria")},
        destination_markets={
            SimpleNamespace(code="DE", name="Germany", country_code="DE"),
        },
        evidence_ids=("evidence-1",),
        scope_is_general=False,
    )

    class Repository:
        def __init__(self, session):
            self.session = session

        def get(self, requirement_id):
            assert requirement_id == "requirement-1"
            return requirement

    monkeypatch.setattr(api, "SqlAlchemyRequirementRepository", Repository)

    response = api.get_requirement("requirement-1", object())

    assert response.id == "requirement-1"
    assert [item.id for item in response.products] == ["cocoa-a", "cocoa-b"]
    assert response.hs_codes[0].code == "1801"
    assert response.origin_countries[0].code == "NG"
    assert response.destination_markets[0].code == "DE"
    assert response.evidence_ids == ["evidence-1"]
    assert response.scope_is_general is False


def test_get_requirement_returns_404_when_missing(monkeypatch) -> None:
    class Repository:
        def __init__(self, session):
            self.session = session

        def get(self, requirement_id):
            return None

    monkeypatch.setattr(api, "SqlAlchemyRequirementRepository", Repository)

    with pytest.raises(HTTPException) as error:
        api.get_requirement("missing", object())

    assert error.value.status_code == 404
    assert error.value.detail == "Requirement not found"
