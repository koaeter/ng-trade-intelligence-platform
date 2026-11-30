from datetime import date
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import apps.api.requirements as api
from packages.domain.catalog.models import Country, HSCode, Market, Product
from packages.domain.requirement.models import Requirement


def test_get_requirement_returns_structured_scope_and_evidence(monkeypatch) -> None:
    requirement = SimpleNamespace(
        id="requirement-1",
        name="Cocoa export checklist",
        effective_from=date(2026, 1, 1),
        effective_to=None,
        products={Product(id="cocoa-b", name="Cocoa B"), Product(id="cocoa-a", name="Cocoa A")},
        hs_codes={HSCode(version_id="HS2022", code="1801", description="Cocoa beans")},
        origin_countries={Country(code="NG", name="Nigeria")},
        destination_markets={Market(code="DE", name="Germany", country_code="DE")},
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



def test_list_requirements_applies_limit_and_offset(monkeypatch) -> None:
    requirements = [
        Requirement(id="requirement-a", name="A", effective_from=date(2026, 1, 1)),
        Requirement(id="requirement-b", name="B", effective_from=date(2026, 1, 1)),
        Requirement(id="requirement-c", name="C", effective_from=date(2026, 1, 1)),
    ]

    class Repository:
        def __init__(self, session):
            self.session = session

        def list_all(self, limit=None, offset=0):
            return requirements[offset : offset + limit if limit is not None else None]

    monkeypatch.setattr(api, "SqlAlchemyRequirementRepository", Repository)

    response = api.list_requirements(limit=1, offset=1, session=object())

    assert [item.id for item in response] == ["requirement-b"]



def test_list_requirement_candidates_passes_scope_filters(monkeypatch) -> None:
    expected = Requirement(
        id="requirement-1",
        name="Cocoa requirement",
        effective_from=date(2026, 1, 1),
    )

    class Repository:
        def __init__(self, session):
            self.session = session

        def find_candidates(self, **kwargs):
            assert kwargs == {
                "product_id": "cocoa",
                "hs_version_id": "HS2022",
                "hs_code": "1801",
                "origin_country_code": "NG",
                "destination_market_code": "DE",
                "effective_on": date(2026, 11, 30),
                "limit": 25,
                "offset": 0,
            }
            return [expected]

    monkeypatch.setattr(api, "SqlAlchemyRequirementRepository", Repository)

    response = api.list_requirement_candidates(
        session=object(),
        product_id="cocoa",
        hs_version_id="HS2022",
        hs_code="1801",
        origin_country_code="NG",
        destination_market_code="DE",
        effective_on=date(2026, 11, 30),
        limit=25,
        offset=0,
    )

    assert [item.id for item in response] == ["requirement-1"]
