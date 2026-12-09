"""Read-only requirement-candidate catalogue query routes."""

from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from infrastructure.database.repositories import (
    SqlAlchemyProvisionRepository,
    SqlAlchemyRequirementCandidateRepository,
    SqlAlchemyRequirementCandidateReviewRepository,
    SqlAlchemyRequirementConditionCandidateRepository,
    SqlAlchemyRequirementScopeCandidateRepository,
)
from infrastructure.database.session import get_session

router = APIRouter(prefix="/api/v1/requirement-candidates", tags=["requirements"])


class RequirementCandidateCatalogueResponse(BaseModel):
    id: str
    provision_id: str
    document_id: str
    proposed_name: str
    text: str
    status: str


@router.get("", response_model=list[RequirementCandidateCatalogueResponse])
def list_requirement_candidates(
    provision_id: Annotated[str, Query(min_length=1, max_length=64)],
    session: Annotated[Session, Depends(get_session)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[RequirementCandidateCatalogueResponse]:
    if SqlAlchemyProvisionRepository(session).get(provision_id) is None:
        raise HTTPException(status_code=404, detail="Provision not found")
    candidates = SqlAlchemyRequirementCandidateRepository(session).list_for_provision(
        provision_id,
        limit=limit,
        offset=offset,
    )
    return [
        RequirementCandidateCatalogueResponse(
            id=candidate.id,
            provision_id=candidate.provision_id,
            document_id=candidate.document_id,
            proposed_name=candidate.proposed_name,
            text=candidate.text,
            status=candidate.status.value,
        )
        for candidate in candidates
    ]


class RequirementScopeCandidateResponse(BaseModel):
    candidate_id: str
    product_ids: list[str]
    hs_codes: list[tuple[str, str]]
    origin_country_codes: list[str]
    destination_market_codes: list[str]
    effective_from: date | None
    effective_to: date | None
    conditions: list[str]
    scope_is_general: bool


@router.get(
    "/{candidate_id}/scope",
    response_model=RequirementScopeCandidateResponse,
)
def get_requirement_candidate_scope(
    candidate_id: str,
    session: Annotated[Session, Depends(get_session)],
) -> RequirementScopeCandidateResponse:
    if SqlAlchemyRequirementCandidateRepository(session).get(candidate_id) is None:
        raise HTTPException(status_code=404, detail="Requirement candidate not found")
    scope = SqlAlchemyRequirementScopeCandidateRepository(session).get(candidate_id)
    if scope is None:
        raise HTTPException(status_code=404, detail="Requirement candidate scope not found")
    return RequirementScopeCandidateResponse(
        candidate_id=scope.candidate_id,
        product_ids=list(scope.product_ids),
        hs_codes=list(scope.hs_codes),
        origin_country_codes=list(scope.origin_country_codes),
        destination_market_codes=list(scope.destination_market_codes),
        effective_from=scope.effective_from,
        effective_to=scope.effective_to,
        conditions=list(scope.conditions),
        scope_is_general=scope.scope_is_general,
    )


class RequirementCandidateReviewResponse(BaseModel):
    id: str
    candidate_id: str
    reviewer_reference: str
    scope_reviewed: bool
    reviewed_at: datetime
    decision: str | None
    scope_is_general: bool | None
    conditions_reviewed: bool


@router.get(
    "/{candidate_id}/reviews",
    response_model=list[RequirementCandidateReviewResponse],
)
def list_requirement_candidate_reviews(
    candidate_id: str,
    session: Annotated[Session, Depends(get_session)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[RequirementCandidateReviewResponse]:
    if SqlAlchemyRequirementCandidateRepository(session).get(candidate_id) is None:
        raise HTTPException(status_code=404, detail="Requirement candidate not found")
    reviews = SqlAlchemyRequirementCandidateReviewRepository(session).list_for_candidate(
        candidate_id,
        limit=limit,
        offset=offset,
    )
    return [
        RequirementCandidateReviewResponse(
            id=review.id,
            candidate_id=review.candidate_id,
            reviewer_reference=review.reviewer_reference,
            scope_reviewed=review.scope_reviewed,
            reviewed_at=review.reviewed_at,
            decision=review.decision.value if review.decision is not None else None,
            scope_is_general=review.scope_is_general,
            conditions_reviewed=review.conditions_reviewed,
        )
        for review in reviews
    ]


class RequirementConditionCandidateResponse(BaseModel):
    candidate_id: str
    field: str
    operator: str
    value: str | None


@router.get(
    "/{candidate_id}/conditions",
    response_model=list[RequirementConditionCandidateResponse],
)
def list_requirement_candidate_conditions(
    candidate_id: str,
    session: Annotated[Session, Depends(get_session)],
) -> list[RequirementConditionCandidateResponse]:
    if SqlAlchemyRequirementCandidateRepository(session).get(candidate_id) is None:
        raise HTTPException(status_code=404, detail="Requirement candidate not found")
    conditions = SqlAlchemyRequirementConditionCandidateRepository(session).list_for_candidate(
        candidate_id
    )
    return [
        RequirementConditionCandidateResponse(
            candidate_id=item.candidate_id,
            field=item.field.value,
            operator=item.operator.value,
            value=item.value,
        )
        for item in conditions
    ]
