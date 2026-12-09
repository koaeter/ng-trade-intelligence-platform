"""Read-only provision-candidate catalogue query routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from infrastructure.database.repositories import (
    SqlAlchemyDocumentRepository,
    SqlAlchemyProvisionCandidateRepository,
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
