"""Read-only requirement-candidate catalogue query routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from infrastructure.database.repositories import (
    SqlAlchemyProvisionRepository,
    SqlAlchemyRequirementCandidateRepository,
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
