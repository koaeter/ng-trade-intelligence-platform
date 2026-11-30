"""Read-only document catalogue query routes."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from infrastructure.database.repositories import SqlAlchemyDocumentRepository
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
