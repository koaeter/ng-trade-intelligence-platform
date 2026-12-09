"""Read-only document catalogue query routes."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from infrastructure.database.repositories import (
    SqlAlchemyDocumentRepository,
    SqlAlchemyProvisionRepository,
)
from infrastructure.database.session import get_session

router = APIRouter(prefix="/api/v1/documents", tags=["sources"])


class DocumentCatalogueResponse(BaseModel):
    id: str
    source_id: str
    title: str
    document_type: str
    publication_date: date | None
    effective_from: date | None
    effective_to: date | None
    version_label: str | None


@router.get("", response_model=list[DocumentCatalogueResponse])
def list_documents(
    session: Annotated[Session, Depends(get_session)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[DocumentCatalogueResponse]:
    documents = SqlAlchemyDocumentRepository(session).list_all(
        limit=limit,
        offset=offset,
    )
    return [
        DocumentCatalogueResponse(
            id=document.id,
            source_id=document.source_id,
            title=document.title,
            document_type=document.document_type,
            publication_date=document.publication_date,
            effective_from=document.effective_from,
            effective_to=document.effective_to,
            version_label=document.version_label,
        )
        for document in documents
    ]



class DocumentProvisionResponse(BaseModel):
    id: str
    document_id: str
    locator: str
    text: str
    provision_type: str
    candidate_id: str | None = None


@router.get("/{document_id}/provisions", response_model=list[DocumentProvisionResponse])
def list_document_provisions(
    document_id: str,
    session: Annotated[Session, Depends(get_session)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[DocumentProvisionResponse]:
    if SqlAlchemyDocumentRepository(session).get(document_id) is None:
        raise HTTPException(status_code=404, detail="Document not found")
    provisions = SqlAlchemyProvisionRepository(session).list_for_document(
        document_id,
        limit=limit,
        offset=offset,
    )
    return [
        DocumentProvisionResponse(
            id=provision.id,
            document_id=provision.document_id,
            locator=provision.locator,
            text=provision.text,
            provision_type=provision.provision_type,
            candidate_id=provision.candidate_id,
        )
        for provision in provisions
    ]
