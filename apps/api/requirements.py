"""Read-only requirement query routes."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from infrastructure.database.repositories import (
    SqlAlchemyCountryRepository,
    SqlAlchemyHSCodeRepository,
    SqlAlchemyMarketRepository,
    SqlAlchemyProductRepository,
    SqlAlchemyRequirementRepository,
    SqlAlchemyRequirementRevisionRepository,
    SqlAlchemyRuleSetMembershipRepository,
    SqlAlchemyRuleSetVersionRepository,
)
from packages.application.requirement.revision_candidate_search import (
    RevisionAwareRequirementCandidateService,
)
from infrastructure.database.session import get_session
from packages.domain.requirement.models import Requirement

router = APIRouter(prefix="/api/v1/requirements", tags=["requirements"])


class RequirementProductResponse(BaseModel):
    id: str
    name: str


class RequirementHSCodeResponse(BaseModel):
    version_id: str
    code: str
    description: str


class RequirementCountryResponse(BaseModel):
    code: str
    name: str


class RequirementMarketResponse(BaseModel):
    code: str
    name: str
    country_code: str | None


class RequirementResponse(BaseModel):
    id: str
    name: str
    effective_from: date
    effective_to: date | None
    products: list[RequirementProductResponse]
    hs_codes: list[RequirementHSCodeResponse]
    origin_countries: list[RequirementCountryResponse]
    destination_markets: list[RequirementMarketResponse]
    evidence_ids: list[str]
    scope_is_general: bool


class RevisionRequirementCandidateResponse(RequirementResponse):
    rule_set_id: str
    rule_set_version: str
    requirement_revision_id: str


def _requirement_response(requirement: Requirement) -> RequirementResponse:
    return RequirementResponse(
        id=requirement.id,
        name=requirement.name,
        effective_from=requirement.effective_from,
        effective_to=requirement.effective_to,
        products=[
            RequirementProductResponse(id=item.id, name=item.name)
            for item in sorted(requirement.products, key=lambda value: value.id)
        ],
        hs_codes=[
            RequirementHSCodeResponse(
                version_id=item.version_id,
                code=item.code,
                description=item.description,
            )
            for item in sorted(
                requirement.hs_codes,
                key=lambda value: (value.version_id, value.code),
            )
        ],
        origin_countries=[
            RequirementCountryResponse(code=item.code, name=item.name)
            for item in sorted(requirement.origin_countries, key=lambda value: value.code)
        ],
        destination_markets=[
            RequirementMarketResponse(
                code=item.code,
                name=item.name,
                country_code=item.country_code,
            )
            for item in sorted(
                requirement.destination_markets,
                key=lambda value: value.code,
            )
        ],
        evidence_ids=list(requirement.evidence_ids),
        scope_is_general=requirement.scope_is_general,
    )


@router.get("", response_model=list[RequirementResponse])
def list_requirements(
    session: Annotated[Session, Depends(get_session)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[RequirementResponse]:
    requirements = SqlAlchemyRequirementRepository(session).list_all(
        limit=limit,
        offset=offset,
    )
    return [_requirement_response(item) for item in requirements]


@router.get(
    "/candidates",
    response_model=list[RevisionRequirementCandidateResponse],
)
def list_requirement_candidates(
    session: Annotated[Session, Depends(get_session)],
    product_id: str | None = Query(default=None, min_length=1, max_length=128),
    hs_version_id: str | None = Query(default=None, min_length=1, max_length=64),
    hs_code: str | None = Query(default=None, min_length=1, max_length=32),
    origin_country_code: str | None = Query(default=None, min_length=2, max_length=3),
    destination_market_code: str | None = Query(default=None, min_length=1, max_length=64),
    effective_on: date | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[RevisionRequirementCandidateResponse]:
    service = RevisionAwareRequirementCandidateService(
        SqlAlchemyRuleSetVersionRepository(session),
        SqlAlchemyRuleSetMembershipRepository(session),
        SqlAlchemyRequirementRevisionRepository(session),
        SqlAlchemyProductRepository(session),
        SqlAlchemyHSCodeRepository(session),
        SqlAlchemyCountryRepository(session),
        SqlAlchemyMarketRepository(session),
    )
    rule_set, candidates = service.find_candidates(
        product_id=product_id,
        hs_version_id=hs_version_id,
        hs_code=hs_code,
        origin_country_code=origin_country_code,
        destination_market_code=destination_market_code,
        effective_on=effective_on,
        limit=limit,
        offset=offset,
    )
    if rule_set is None:
        return []
    responses = []
    for revision, requirement in candidates:
        response = _requirement_response(requirement)
        responses.append(
            RevisionRequirementCandidateResponse(
                **response.model_dump(),
                rule_set_id=rule_set.id,
                rule_set_version=rule_set.version,
                requirement_revision_id=revision.id,
            )
        )
    return responses


@router.get("/{requirement_id}", response_model=RequirementResponse)
def get_requirement(
    requirement_id: str,
    session: Annotated[Session, Depends(get_session)],
) -> RequirementResponse:
    requirement = SqlAlchemyRequirementRepository(session).get(requirement_id)
    if requirement is None:
        raise HTTPException(status_code=404, detail="Requirement not found")
    return _requirement_response(requirement)
