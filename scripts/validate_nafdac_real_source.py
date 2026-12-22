"""Run an isolated, provenance-preserving NAFDAC source validation."""

from __future__ import annotations

import json
import os
from pathlib import Path
from uuid import uuid4

from infrastructure.acquisition.http import HTTPSourceFetcher
from infrastructure.database.authority_endpoint_repositories import (
    SqlAlchemyAuthorityEndpointRepository,
)
from infrastructure.database.document_repositories import SqlAlchemyDocumentRepository
from infrastructure.database.repositories import (
    SqlAlchemyAcquisitionEventRepository,
    SqlAlchemyExtractedTextRepository,
    SqlAlchemyExtractionRunRepository,
    SqlAlchemyExtractionSegmentRepository,
    SqlAlchemyProvisionCandidateRepository,
    SqlAlchemySourceArtifactRepository,
    SqlAlchemySourceRepository,
)
from infrastructure.database.session import SessionFactory
from infrastructure.extraction.pdf import PDFExtractor
from infrastructure.security.clamav import configured_malware_scanner
from infrastructure.storage.local import LocalObjectStorage
from packages.application.source.artifact_acquisition import ArtifactAcquisitionService
from packages.application.source.content_validation import ContentValidationService
from packages.application.source.document_extraction import ExtractedTextService
from packages.application.source.extract_provision_candidates import (
    ExtractProvisionCandidates,
)
from packages.application.source.extract_registered_artifact import (
    ExtractRegisteredArtifact,
)
from packages.application.source.registered_document_ingestion import (
    IngestRegisteredDocument,
)
from packages.application.source.source_acquisition import (
    RegisteredSourceAcquisitionService,
    SourceAcquisitionPolicy,
)
from packages.application.source.source_ingestion import SourceIngestionService
from packages.application.source.verify_authority_endpoint import (
    VerifyAuthorityEndpoint,
)

SOURCE_ID = "nafdac-food-export-permit-guideline"
_CURRENT_PHASE = "initialization"
DOCUMENT_ID = "doc-nafdac-food-export-permit-guideline"
ENDPOINT_ID = "nafdac-food-export-permit-guideline"
OFFICIAL_URL = (
    "https://nafdac.gov.ng/wp-content/uploads/Files/Resources/Guidelines/FOOD/"
    "Guidelines-For-Export-Of-Food-Commodities-Processed-Or-Semi-Processed-Foods_Export-Permit.pdf"
)


def _assert_candidate_integrity(segments, candidates) -> None:
    """Fail validation if candidate spans do not faithfully partition source text."""
    segment_by_id = {segment.id: segment for segment in segments}
    candidates_by_segment = {segment_id: [] for segment_id in segment_by_id}
    candidate_ids = [candidate.id for candidate in candidates]
    if len(candidate_ids) != len(set(candidate_ids)):
        raise RuntimeError("Provision candidate IDs are not unique")

    for candidate in candidates:
        segment = segment_by_id.get(candidate.extraction_segment_id)
        if segment is None:
            raise RuntimeError(
                f"Candidate {candidate.id} references a missing extraction segment"
            )
        start = candidate.source_start
        end = candidate.source_end
        if not isinstance(start, int) or not isinstance(end, int):
            raise RuntimeError(f"Candidate {candidate.id} has non-integer source offsets")
        if start < 0 or end <= start or end > len(segment.text):
            raise RuntimeError(f"Candidate {candidate.id} has out-of-range source offsets")
        if segment.text[start:end] != candidate.text:
            raise RuntimeError(f"Candidate {candidate.id} text does not match its source span")
        candidates_by_segment[segment.id].append(candidate)

    for segment_id, segment in segment_by_id.items():
        spans = sorted(
            candidates_by_segment[segment_id],
            key=lambda candidate: (candidate.source_start, candidate.source_end),
        )
        if not segment.text.strip():
            if spans:
                raise RuntimeError(f"Whitespace-only segment {segment_id} has candidates")
            continue
        if not spans:
            raise RuntimeError(f"Non-empty segment {segment_id} has no candidates")

        cursor = 0
        for candidate in spans:
            if candidate.source_start < cursor:
                raise RuntimeError(f"Candidate spans overlap in segment {segment_id}")
            if segment.text[cursor:candidate.source_start].strip():
                raise RuntimeError(f"Candidate spans leave source text uncovered in {segment_id}")
            cursor = candidate.source_end
        if segment.text[cursor:].strip():
            raise RuntimeError(
                f"Candidate spans leave trailing source text uncovered in {segment_id}"
            )



def _run_validation() -> None:
    global _CURRENT_PHASE
    if not os.getenv("TRADE_CLAMAV_HOST"):
        raise RuntimeError("TRADE_CLAMAV_HOST is required for real-source validation")

    storage_root = os.getenv("TRADE_OBJECT_STORAGE_ROOT", ".data/nafdac-source-artifacts")
    storage = LocalObjectStorage(storage_root)
    scanner = configured_malware_scanner()
    validator = ContentValidationService(scanner)
    artifact_acquisition = ArtifactAcquisitionService(
        storage,
        validator=validator,
    )
    fetcher = HTTPSourceFetcher(
        SourceAcquisitionPolicy(
            allowed_hosts=frozenset({"nafdac.gov.ng"}),
            user_agent="NG-Trade-Intelligence-Platform/1.0 (source-validation)",
        )
    )

    with SessionFactory() as session:
        sources = SqlAlchemySourceRepository(session)
        documents = SqlAlchemyDocumentRepository(session)
        endpoints = SqlAlchemyAuthorityEndpointRepository(session)
        events = SqlAlchemyAcquisitionEventRepository(session)
        artifacts = SqlAlchemySourceArtifactRepository(session)

        source = sources.get(SOURCE_ID)
        document = documents.get(DOCUMENT_ID)
        endpoint = endpoints.get(ENDPOINT_ID)
        if source is None or document is None or endpoint is None:
            raise RuntimeError(
                "NAFDAC source, document, and endpoint must be seeded before validation"
            )
        if (
            source.official_url != OFFICIAL_URL
            or endpoint.url != OFFICIAL_URL
            or source.endpoint_id != ENDPOINT_ID
            or document.source_id != SOURCE_ID
        ):
            raise RuntimeError("Seeded NAFDAC registry identity does not match the expected URL")

        _CURRENT_PHASE = "endpoint_verification"
        verifier = VerifyAuthorityEndpoint(endpoints)
        try:
            verified = verifier.execute(ENDPOINT_ID, fetcher)
            session.commit()
        except Exception:
            # Preserve the FAILED verification status and diagnostic note.
            session.commit()
            raise

        if verified.verification_status.value != "VERIFIED":
            raise RuntimeError("NAFDAC endpoint did not reach VERIFIED state")

        _CURRENT_PHASE = "source_acquisition_and_artifact_persistence"
        ingestion = SourceIngestionService(
            artifact_acquisition,
            artifacts,
            sources,
            acquisition_events=events,
        )
        registered_acquisition = RegisteredSourceAcquisitionService(
            sources,
            endpoints,
            events,
        )
        workflow = IngestRegisteredDocument(
            sources,
            documents,
            registered_acquisition,
            ingestion,
        )
        storage_key = f"{SOURCE_ID}/{uuid4().hex}.pdf"
        try:
            acquired = workflow.execute(
                SOURCE_ID,
                DOCUMENT_ID,
                storage_key,
                fetcher,
                user_agent="NG-Trade-Intelligence-Platform/1.0 (source-validation)",
            )
            session.commit()
        except Exception:
            # Preserve the acquisition attempt if its transaction is still usable.
            try:
                session.commit()
            except Exception:
                session.rollback()
            raise

        _CURRENT_PHASE = "document_extraction_and_segment_persistence"
        extracted_texts = SqlAlchemyExtractedTextRepository(session)
        extraction_runs = SqlAlchemyExtractionRunRepository(session)
        extraction_segments = SqlAlchemyExtractionSegmentRepository(session)
        extracted = ExtractRegisteredArtifact(
            artifacts,
            sources,
            extracted_texts,
            extraction_runs,
            extraction_segments,
            ExtractedTextService(storage, [PDFExtractor()]),
        )
        try:
            persisted = extracted.execute(acquired.artifact.id)
            session.commit()
        except Exception:
            session.rollback()
            raise

        _CURRENT_PHASE = "provision_candidate_extraction_and_persistence"
        candidate_extraction = ExtractProvisionCandidates(
            artifacts,
            documents,
            sources,
            extraction_runs,
            extraction_segments,
            SqlAlchemyProvisionCandidateRepository(session),
        )
        try:
            candidates = candidate_extraction.execute(acquired.artifact.id)
            session.commit()
        except Exception:
            session.rollback()
            raise

        _assert_candidate_integrity(persisted.segments, candidates.candidates)

        _CURRENT_PHASE = "report_assembly"
        acquisition_event = events.get(acquired.acquisition_event_id)
        if acquisition_event is None:
            raise RuntimeError("Persisted acquisition event could not be reloaded")

        current_source = sources.get(SOURCE_ID)
        if current_source is None:
            raise RuntimeError("NAFDAC source could not be reloaded after candidate extraction")

        segment_by_id = {segment.id: segment for segment in persisted.segments}
        candidate_records = []
        for candidate in candidates.candidates:
            segment = segment_by_id.get(candidate.extraction_segment_id)
            if segment is None:
                raise RuntimeError(
                    f"Candidate {candidate.id} references a missing extraction segment"
                )
            candidate_records.append(
                {
                    "candidate_id": candidate.id,
                    "document_id": candidate.document_id,
                    "artifact_id": candidate.artifact_id,
                    "extraction_run_id": candidates.extraction_run_id,
                    "extraction_segment_id": candidate.extraction_segment_id,
                    "candidate_text": candidate.text,
                    "candidate_locator": candidate.locator,
                    "candidate_source_start": candidate.source_start,
                    "candidate_source_end": candidate.source_end,
                    "candidate_type": candidate.candidate_type,
                    "candidate_status": candidate.status.value,
                    "segment_sequence": segment.sequence,
                    "segment_page_number": segment.page_number,
                    "segment_section": segment.section,
                    "segment_source_start": segment.source_start,
                    "segment_source_end": segment.source_end,
                    "segment_locator": segment.locator,
                    "segment_text": segment.text,
                }
            )

        report = {
            "report_schema_version": 1,
            "workflow_status": "SUCCEEDED",
            "validation_scope": {
                "human_review": "NOT_STARTED",
                "requirement_promotion": "NOT_PERFORMED",
                "legal_status_assessment": "NOT_PERFORMED",
                "candidate_interpretation": "NOT_PERFORMED",
            },
            "source": {
                "source_id": SOURCE_ID,
                "document_id": DOCUMENT_ID,
                "document_title": document.title,
                "official_url": OFFICIAL_URL,
                "endpoint_verification": verified.verification_status.value,
                "source_lifecycle_status": current_source.status.value,
            },
            "acquisition": {
                "acquisition_event_id": acquired.acquisition_event_id,
                "artifact_id": acquired.artifact.id,
                "artifact_sha256": acquired.artifact.checksum_sha256,
                "artifact_size_bytes": acquisition_event.content_length,
                "mime_type": acquired.artifact.mime_type,
                "requested_url": acquisition_event.requested_url,
                "retrieved_url": acquisition_event.retrieved_url,
                "http_status": acquisition_event.http_status,
                "content_type": acquisition_event.content_type,
            },
            "extraction": {
                "extraction_run_id": persisted.extraction_run.id,
                "input_checksum_sha256": persisted.extraction_run.input_checksum_sha256,
                "extractor": persisted.result.extractor,
                "extractor_version": persisted.result.extractor_version,
                "ocr_used": persisted.result.ocr_used,
                "page_count": persisted.result.page_count,
                "extracted_character_count": len(persisted.result.text),
                "extracted_text": persisted.result.text,
                "segments": [
                    {
                        "segment_id": segment.id,
                        "sequence": segment.sequence,
                        "page_number": segment.page_number,
                        "section": segment.section,
                        "source_start": segment.source_start,
                        "source_end": segment.source_end,
                        "locator": segment.locator,
                        "text": segment.text,
                    }
                    for segment in persisted.segments
                ],
            },
            "provision_candidates": candidate_records,
            "provision_candidate_count": len(candidate_records),
        }
        report_path = Path(
            os.getenv("NAFDAC_REPORT_PATH", "artifacts/nafdac-validation-report.json")
        )
        report_path.parent.mkdir(parents=True, exist_ok=True)
        _CURRENT_PHASE = "report_write"
        report_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))


def main() -> None:
    """Run validation and always leave a machine-readable outcome report."""
    report_path = Path(os.getenv("NAFDAC_REPORT_PATH", "artifacts/nafdac-validation-report.json"))
    try:
        _run_validation()
    except Exception as exc:
        report = {
            "report_schema_version": 1,
            "workflow_status": "FAILED",
            "failed_phase": _CURRENT_PHASE,
            "error_type": type(exc).__name__,
            "error_message": str(exc),
            "validation_scope": {
                "human_review": "NOT_STARTED",
                "requirement_promotion": "NOT_PERFORMED",
                "legal_status_assessment": "NOT_PERFORMED",
            },
        }
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
        raise


if __name__ == "__main__":
    main()
