"""Read-only evidence catalogue query routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from infrastructure.database.repositories import SqlAlchemyEvidenceRepository
from infrastructure.database.session import get_session

router = APIRouter(prefix="/api/v1/evidence", tags=["evidence"])


class EvidenceCatalogueResponse(BaseModel):
    id: str
    evidence_type: str
    source_id: str
    locator: str
    excerpt: str
    verified: bool
    document_id: str | None
    provision_id: str | None


@router.get("", response_model=list[EvidenceCatalogueResponse])
def list_evidence(
    session: Annotated[Session, Depends(get_session)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[EvidenceCatalogueResponse]:
    evidence_items = SqlAlchemyEvidenceRepository(session).list_all(
        limit=limit,
        offset=offset,
    )
    return [
        EvidenceCatalogueResponse(
            id=evidence.id,
            evidence_type=evidence.evidence_type,
            source_id=evidence.source_id,
            locator=evidence.locator,
            excerpt=evidence.excerpt,
            verified=evidence.verified,
            document_id=evidence.document_id,
            provision_id=evidence.provision_id,
        )
        for evidence in evidence_items
    ]
