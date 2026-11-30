"""Read-only provision catalogue query routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from infrastructure.database.repositories import SqlAlchemyProvisionRepository
from infrastructure.database.session import get_session

router = APIRouter(prefix="/api/v1/provisions", tags=["sources"])


class ProvisionCatalogueResponse(BaseModel):
    id: str
    document_id: str
    locator: str
    text: str
    provision_type: str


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
        )
        for provision in provisions
    ]
