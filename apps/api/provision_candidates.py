"""Read-only provision-candidate catalogue query routes."""

from datetime import date, datetime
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
    source_start: int | None
    source_end: int | None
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
            source_start=candidate.source_start,
            source_end=candidate.source_end,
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


class ReviewPackageSourceResponse(BaseModel):
    id: str
    name: str
    organization: str
    source_type: str
    jurisdiction: str | None
    official_url: str | None
    status: str


class ReviewPackageDocumentResponse(BaseModel):
    id: str
    title: str
    document_type: str
    publication_date: date | None
    effective_from: date | None
    effective_to: date | None
    version_label: str | None


class ReviewPackageArtifactResponse(BaseModel):
    id: str
    kind: str
    checksum_sha256: str
    acquired_at: datetime
    mime_type: str | None
    original_filename: str | None
    processing_state: str
    acquisition_event_id: str | None


class ReviewPackageExtractionResponse(BaseModel):
    id: str
    artifact_id: str
    input_checksum_sha256: str
    extractor: str
    extractor_version: str
    extracted_at: datetime
    ocr_used: bool


class ReviewPackageSegmentResponse(BaseModel):
    id: str
    artifact_id: str
    extraction_id: str | None
    sequence: int
    text: str
    page_number: int | None
    section: str | None
    source_start: int | None
    source_end: int | None
    locator: str | None


class ReviewPackageContextSegmentResponse(ReviewPackageSegmentResponse):
    relationship: str


class ProvisionCandidateReviewPackageResponse(BaseModel):
    candidate: ProvisionCandidateCatalogueResponse
    source: ReviewPackageSourceResponse
    document: ReviewPackageDocumentResponse
    artifact: ReviewPackageArtifactResponse
    extraction: ReviewPackageExtractionResponse
    segment: ReviewPackageSegmentResponse
    context_segments: list[ReviewPackageContextSegmentResponse]
    reviews: list[ProvisionCandidateReviewResponse]


@router.get(
    "/{candidate_id}/review-package",
    response_model=ProvisionCandidateReviewPackageResponse,
)
def get_provision_candidate_review_package(
    candidate_id: str,
    session: Annotated[Session, Depends(get_session)],
    review_limit: int = Query(default=100, ge=1, le=500),
    review_offset: int = Query(default=0, ge=0),
) -> ProvisionCandidateReviewPackageResponse:
    """Assemble read-only candidate context with verified provenance links."""
    from infrastructure.database.repositories import (
        SqlAlchemyExtractionRunRepository,
        SqlAlchemyExtractionSegmentRepository,
        SqlAlchemySourceArtifactRepository,
        SqlAlchemySourceRepository,
    )

    candidate = SqlAlchemyProvisionCandidateRepository(session).get(candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Provision candidate not found")

    document = SqlAlchemyDocumentRepository(session).get(candidate.document_id)
    if document is None:
        raise HTTPException(status_code=409, detail="Candidate document provenance is missing")
    source = SqlAlchemySourceRepository(session).get(document.source_id)
    if source is None:
        raise HTTPException(status_code=409, detail="Candidate source provenance is missing")
    artifact = SqlAlchemySourceArtifactRepository(session).get(candidate.artifact_id)
    if artifact is None:
        raise HTTPException(status_code=409, detail="Candidate artifact provenance is missing")
    segment = SqlAlchemyExtractionSegmentRepository(session).get(candidate.extraction_segment_id)
    if segment is None:
        raise HTTPException(status_code=409, detail="Candidate extraction segment is missing")

    if artifact.document_id != document.id or artifact.source_id != source.id:
        raise HTTPException(
            status_code=409, detail="Candidate artifact associations are inconsistent"
        )
    if segment.artifact_id != artifact.id:
        raise HTTPException(
            status_code=409,
            detail="Candidate segment artifact association is inconsistent",
        )
    if candidate.source_start is None and candidate.source_end is None:
        content_matches = segment.text == candidate.text
        locator_matches = (segment.locator or "") == candidate.locator
    elif candidate.source_start is None or candidate.source_end is None:
        content_matches = False
        locator_matches = False
    else:
        content_matches = (
            0 <= candidate.source_start < candidate.source_end <= len(segment.text)
            and segment.text[candidate.source_start : candidate.source_end] == candidate.text
        )
        parent_locator = segment.locator
        if parent_locator is None:
            parent_locator = (
                f"page={segment.page_number};sequence={segment.sequence}"
                if segment.page_number is not None
                else f"sequence={segment.sequence}"
            )
        locator_matches = candidate.locator == (
            f"{parent_locator};segment_chars={candidate.source_start}-{candidate.source_end}"
        )
    if not content_matches or not locator_matches:
        raise HTTPException(
            status_code=409,
            detail="Candidate content does not match its extraction segment",
        )
    if not segment.extraction_id:
        raise HTTPException(
            status_code=409, detail="Candidate segment has no extraction-run provenance"
        )

    extraction = SqlAlchemyExtractionRunRepository(session).get(segment.extraction_id)
    if extraction is None or extraction.artifact_id != artifact.id:
        raise HTTPException(
            status_code=409,
            detail="Candidate extraction-run provenance is inconsistent",
        )
    if extraction.input_checksum_sha256 != artifact.checksum_sha256:
        raise HTTPException(
            status_code=409,
            detail="Extraction input checksum does not match the acquired artifact",
        )

    extraction_segments = SqlAlchemyExtractionSegmentRepository(session).list_for_extraction(
        extraction.id
    )
    matching_segments = [item for item in extraction_segments if item.id == segment.id]
    if len(matching_segments) != 1:
        raise HTTPException(
            status_code=409,
            detail="Candidate segment is not uniquely present in its extraction run",
        )
    if any(
        item.artifact_id != artifact.id or item.extraction_id != extraction.id
        for item in extraction_segments
    ):
        raise HTTPException(
            status_code=409,
            detail="Extraction context contains inconsistent artifact provenance",
        )
    ordered_segments = sorted(extraction_segments, key=lambda item: item.sequence)
    current_index = next(
        index for index, item in enumerate(ordered_segments) if item.id == segment.id
    )
    context_relationships = []
    if current_index > 0:
        context_relationships.append((ordered_segments[current_index - 1], "PREVIOUS"))
    context_relationships.append((ordered_segments[current_index], "CURRENT"))
    if current_index + 1 < len(ordered_segments):
        context_relationships.append((ordered_segments[current_index + 1], "NEXT"))

    reviews = SqlAlchemyProvisionCandidateReviewRepository(session).list_for_candidate(
        candidate_id,
        limit=review_limit,
        offset=review_offset,
    )
    return ProvisionCandidateReviewPackageResponse(
        candidate=ProvisionCandidateCatalogueResponse(
            id=candidate.id,
            document_id=candidate.document_id,
            artifact_id=candidate.artifact_id,
            extraction_segment_id=candidate.extraction_segment_id,
            text=candidate.text,
            locator=candidate.locator,
            source_start=candidate.source_start,
            source_end=candidate.source_end,
            candidate_type=candidate.candidate_type,
            status=candidate.status.value,
        ),
        source=ReviewPackageSourceResponse(
            id=source.id,
            name=source.name,
            organization=source.organization,
            source_type=source.source_type,
            jurisdiction=source.jurisdiction,
            official_url=source.official_url,
            status=source.status.value,
        ),
        document=ReviewPackageDocumentResponse(
            id=document.id,
            title=document.title,
            document_type=document.document_type,
            publication_date=document.publication_date,
            effective_from=document.effective_from,
            effective_to=document.effective_to,
            version_label=document.version_label,
        ),
        artifact=ReviewPackageArtifactResponse(
            id=artifact.id,
            kind=artifact.kind.value,
            checksum_sha256=artifact.checksum_sha256,
            acquired_at=artifact.acquired_at,
            mime_type=artifact.mime_type,
            original_filename=artifact.original_filename,
            processing_state=artifact.processing_state.value,
            acquisition_event_id=artifact.acquisition_event_id,
        ),
        extraction=ReviewPackageExtractionResponse(
            id=extraction.id,
            artifact_id=extraction.artifact_id,
            input_checksum_sha256=extraction.input_checksum_sha256,
            extractor=extraction.extractor,
            extractor_version=extraction.extractor_version,
            extracted_at=extraction.extracted_at,
            ocr_used=extraction.ocr_used,
        ),
        segment=ReviewPackageSegmentResponse(
            id=segment.id,
            artifact_id=segment.artifact_id,
            extraction_id=segment.extraction_id,
            sequence=segment.sequence,
            text=segment.text,
            page_number=segment.page_number,
            section=segment.section,
            source_start=segment.source_start,
            source_end=segment.source_end,
            locator=segment.locator,
        ),
        context_segments=[
            ReviewPackageContextSegmentResponse(
                id=item.id,
                artifact_id=item.artifact_id,
                extraction_id=item.extraction_id,
                sequence=item.sequence,
                text=item.text,
                page_number=item.page_number,
                section=item.section,
                source_start=item.source_start,
                source_end=item.source_end,
                locator=item.locator,
                relationship=relationship,
            )
            for item, relationship in context_relationships
        ],
        reviews=[
            ProvisionCandidateReviewResponse(
                id=review.id,
                candidate_id=review.candidate_id,
                reviewer_reference=review.reviewer_reference,
                decision=review.decision.value,
                reason=review.reason,
                reviewed_at=review.reviewed_at,
            )
            for review in reviews
        ],
    )
