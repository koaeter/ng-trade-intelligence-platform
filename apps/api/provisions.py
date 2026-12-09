"""Read-only provision catalogue query routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.evidence import EvidenceCatalogueResponse
from infrastructure.database.repositories import (
    SqlAlchemyEvidenceRepository,
    SqlAlchemyProvisionRepository,
)
from infrastructure.database.session import get_session

router = APIRouter(prefix="/api/v1/provisions", tags=["sources"])


class ProvisionCatalogueResponse(BaseModel):
    id: str
    document_id: str
    locator: str
    text: str
    provision_type: str
    candidate_id: str | None = None


@router.get("", response_model=list[ProvisionCatalogueResponse])
def list_provisions(
    session: Annotated[Session, Depends(get_session)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ProvisionCatalogueResponse]:
    provisions = SqlAlchemyProvisionRepository(session).list_all(
        limit=limit,
        offset=offset,
    )
    return [
        ProvisionCatalogueResponse(
            id=provision.id,
            document_id=provision.document_id,
            locator=provision.locator,
            text=provision.text,
            provision_type=provision.provision_type,
            candidate_id=provision.candidate_id,
        )
        for provision in provisions
    ]



@router.get("/{provision_id}/evidence", response_model=list[EvidenceCatalogueResponse])
def list_provision_evidence(
    provision_id: str,
    session: Annotated[Session, Depends(get_session)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[EvidenceCatalogueResponse]:
    if SqlAlchemyProvisionRepository(session).get(provision_id) is None:
        raise HTTPException(status_code=404, detail="Provision not found")
    evidence_items = SqlAlchemyEvidenceRepository(session).list_for_provision(
        provision_id,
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
