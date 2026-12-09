"""Read-only provision-candidate catalogue query routes."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from infrastructure.database.repositories import (
    SqlAlchemyDocumentRepository,
    SqlAlchemyProvisionCandidateRepository,
    SqlAlchemyProvisionCandidateReviewRepository,
)
from infrastructure.database.session import get_session

router = APIRouter(prefix="/api/v1/provision-candidates", tags=["sources"])


class ProvisionCandidateCatalogueResponse(BaseModel):
    id: str
    document_id: str
    artifact_id: str
    extraction_segment_id: str
    text: str
    locator: str
    candidate_type: str
    status: str


@router.get("", response_model=list[ProvisionCandidateCatalogueResponse])
def list_provision_candidates(
    document_id: Annotated[str, Query(min_length=1, max_length=64)],
    session: Annotated[Session, Depends(get_session)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ProvisionCandidateCatalogueResponse]:
    if SqlAlchemyDocumentRepository(session).get(document_id) is None:
        raise HTTPException(status_code=404, detail="Document not found")
    candidates = SqlAlchemyProvisionCandidateRepository(session).list_for_document(
        document_id,
        limit=limit,
        offset=offset,
    )
    return [
        ProvisionCandidateCatalogueResponse(
            id=candidate.id,
            document_id=candidate.document_id,
            artifact_id=candidate.artifact_id,
            extraction_segment_id=candidate.extraction_segment_id,
            text=candidate.text,
            locator=candidate.locator,
            candidate_type=candidate.candidate_type,
            status=candidate.status.value,
        )
        for candidate in candidates
    ]


class ProvisionCandidateReviewResponse(BaseModel):
    id: str
    candidate_id: str
    reviewer_reference: str
    decision: str
    reason: str | None
    reviewed_at: datetime


@router.get(
    "/{candidate_id}/reviews",
    response_model=list[ProvisionCandidateReviewResponse],
)
def list_provision_candidate_reviews(
    candidate_id: str,
    session: Annotated[Session, Depends(get_session)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ProvisionCandidateReviewResponse]:
    if SqlAlchemyProvisionCandidateRepository(session).get(candidate_id) is None:
        raise HTTPException(status_code=404, detail="Provision candidate not found")
    reviews = SqlAlchemyProvisionCandidateReviewRepository(session).list_for_candidate(
        candidate_id,
        limit=limit,
        offset=offset,
    )
    return [
        ProvisionCandidateReviewResponse(
            id=review.id,
            candidate_id=review.candidate_id,
            reviewer_reference=review.reviewer_reference,
            decision=review.decision.value,
            reason=review.reason,
            reviewed_at=review.reviewed_at,
        )
        for review in reviews
    ]
