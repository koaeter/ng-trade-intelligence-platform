"""Run an isolated, provenance-preserving NAFDAC source validation."""

from __future__ import annotations

import json
import os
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
from packages.application.source.extract_provision_candidates import ExtractProvisionCandidates
from packages.application.source.extract_registered_artifact import ExtractRegisteredArtifact
from packages.application.source.registered_document_ingestion import IngestRegisteredDocument
from packages.application.source.source_acquisition import (
    RegisteredSourceAcquisitionService,
    SourceAcquisitionPolicy,
)
from packages.application.source.source_ingestion import SourceIngestionService
from packages.application.source.verify_authority_endpoint import VerifyAuthorityEndpoint

SOURCE_ID = "nafdac-food-export-permit-guideline"
DOCUMENT_ID = "doc-nafdac-food-export-permit-guideline"
ENDPOINT_ID = "nafdac-food-export-permit-guideline"
OFFICIAL_URL = (
    "https://nafdac.gov.ng/wp-content/uploads/Files/Resources/Guidelines/FOOD/"
    "Guidelines-For-Export-Of-Food-Commodities-Processed-Or-Semi-Processed-Foods_Export-Permit.pdf"
)


def main() -> None:
    if not os.getenv("TRADE_CLAMAV_HOST"):
        raise RuntimeError("TRADE_CLAMAV_HOST is required for real-source validation")

    storage_root = os.getenv(
        "TRADE_OBJECT_STORAGE_ROOT", ".data/nafdac-source-artifacts"
    )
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

        extracted = ExtractRegisteredArtifact(
            artifacts,
            sources,
            SqlAlchemyExtractedTextRepository(session),
            SqlAlchemyExtractionRunRepository(session),
            SqlAlchemyExtractionSegmentRepository(session),
            ExtractedTextService(storage, [PDFExtractor()]),
        )
        try:
            persisted = extracted.execute(acquired.artifact.id)
            session.commit()
        except Exception:
            session.rollback()
            raise

        candidate_extraction = ExtractProvisionCandidates(
            artifacts,
            documents,
            sources,
            SqlAlchemyExtractionRunRepository(session),
            SqlAlchemyExtractionSegmentRepository(session),
            SqlAlchemyProvisionCandidateRepository(session),
        )
        try:
            candidates = candidate_extraction.execute(acquired.artifact.id)
            session.commit()
        except Exception:
            session.rollback()
            raise

        acquisition_event = events.get(acquired.acquisition_event_id)
        if acquisition_event is None:
            raise RuntimeError("Persisted acquisition event could not be reloaded")

        current_source = sources.get(SOURCE_ID)
        if current_source is None:
            raise RuntimeError("NAFDAC source could not be reloaded after candidate extraction")

        print(
            json.dumps(
                {
                    "source_id": SOURCE_ID,
                    "document_id": DOCUMENT_ID,
                    "endpoint_verification": verified.verification_status.value,
                    "acquisition_event_id": acquired.acquisition_event_id,
                    "artifact_id": acquired.artifact.id,
                    "artifact_sha256": acquired.artifact.checksum_sha256,
                    "artifact_size_bytes": acquisition_event.content_length,
                    "mime_type": acquired.artifact.mime_type,
                    "extraction_run_id": persisted.extraction_run.id,
                    "page_count": persisted.result.page_count,
                    "extracted_character_count": len(persisted.result.text),
                    "segment_count": len(persisted.segments),
                    "provision_candidate_count": len(candidates.candidates),
                    "provision_candidate_ids": [
                        candidate.id for candidate in candidates.candidates
                    ],
                    "provision_candidates_status": "UNCLASSIFIED",
                    "source_lifecycle_status": current_source.status.value,
                    "extractor": persisted.result.extractor,
                    "extractor_version": persisted.result.extractor_version,
                    "human_review": "NOT_STARTED",
                    "requirement_promotion": "NOT_PERFORMED",
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
