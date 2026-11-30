"""Read-only source catalogue query routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from apps.api.documents import DocumentCatalogueResponse
from infrastructure.database.repositories import (
    SqlAlchemyDocumentRepository,
    SqlAlchemySourceRepository,
)
from infrastructure.database.session import get_session

router = APIRouter(prefix="/api/v1/sources", tags=["sources"])


class SourceResponse(BaseModel):
    id: str
    name: str
    organization: str
    source_type: str
    jurisdiction: str | None
    official_url: str | None
    status: str
    endpoint_id: str | None


@router.get("", response_model=list[SourceResponse])
def list_sources(
    session: Annotated[Session, Depends(get_session)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[SourceResponse]:
    sources = SqlAlchemySourceRepository(session).list_all(
        limit=limit,
        offset=offset,
    )
    return [
        SourceResponse(
            id=source.id,
            name=source.name,
            organization=source.organization,
            source_type=source.source_type,
            jurisdiction=source.jurisdiction,
            official_url=source.official_url,
            status=source.status.value,
            endpoint_id=source.endpoint_id,
        )
        for source in sources
    ]



@router.get("/{source_id}/documents", response_model=list[DocumentCatalogueResponse])
def list_source_documents(
    source_id: str,
    session: Annotated[Session, Depends(get_session)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[DocumentCatalogueResponse]:
    if SqlAlchemySourceRepository(session).get(source_id) is None:
        raise HTTPException(status_code=404, detail="Source not found")
    documents = SqlAlchemyDocumentRepository(session).list_for_source(
        source_id,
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
