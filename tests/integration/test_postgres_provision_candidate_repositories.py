"""PostgreSQL integration tests for provision candidate list and review repositories."""

import os
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from infrastructure.database.base import Base
from infrastructure.database.models import (
    DocumentModel,
    SourceArtifactModel,
    SourceModel,
)
from infrastructure.database.repositories import (
    SqlAlchemyProvisionCandidateRepository,
    SqlAlchemyProvisionCandidateReviewRepository,
)
from packages.domain.source.provision_candidates import (
    ProvisionCandidate,
    ProvisionCandidateStatus,
)


@pytest.mark.integration
def test_postgres_candidate_list_and_review_repository_round_trip() -> None:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not configured")

    engine = create_engine(database_url)
    schema_name = f"candidate_repo_test_{uuid4().hex}"
    quoted_schema = f'"{schema_name}"'

    try:
        with engine.connect() as connection:
            connection.execute(text(f"CREATE SCHEMA {quoted_schema}"))
            connection.execute(text(f"SET search_path TO {quoted_schema}"))
            connection.commit()
            Base.metadata.create_all(connection)

            with Session(bind=connection) as session:
                session.add(
                    SourceModel(
                        id="source-1",
                        name="Integration source",
                        organization="Integration authority",
                        source_type="OFFICIAL_GUIDELINE",
                        jurisdiction="NG",
                    )
                )
                session.flush()
                session.add(
                    DocumentModel(
                        id="document-1",
                        source_id="source-1",
                        title="Integration document",
                        document_type="GUIDELINE",
                    )
                )
                session.flush()
                session.add(
                    SourceArtifactModel(
                        id="artifact-1",
                        source_id="source-1",
                        document_id="document-1",
                        kind="PDF",
                        storage_key="integration/artifact.pdf",
                        checksum_sha256="a" * 64,
                        acquired_at=datetime(2026, 12, 1, tzinfo=UTC),
                        mime_type="application/pdf",
                        processing_state="EXTRACTED",
                    )
                )
                session.flush()

                candidate_repository = SqlAlchemyProvisionCandidateRepository(session)
                review_repository = SqlAlchemyProvisionCandidateReviewRepository(
                    session
                )
                for candidate_id in ("candidate-b", "candidate-a", "candidate-c"):
                    segment_id = f"segment-{candidate_id}"
                    session.execute(
                        text(
                            """
                            INSERT INTO extraction_runs (
                                id, artifact_id, input_checksum_sha256, extractor,
                                extractor_version, extracted_at, ocr_used
                            ) VALUES (
                                :run_id, 'artifact-1', :checksum, 'integration-extractor',
                                '1', :extracted_at, false
                            )
                            ON CONFLICT (id) DO NOTHING
                            """
                        ),
                        {
                            "run_id": f"run-{candidate_id}",
                            "checksum": "b" * 64,
                            "extracted_at": datetime(2026, 12, 1, tzinfo=UTC),
                        },
                    )
                    session.execute(
                        text(
                            """
                            INSERT INTO extraction_segments (
                                id, artifact_id, extraction_id, sequence, text, page_number, locator
                            ) VALUES (
                                :segment_id, 'artifact-1', :run_id, :sequence,
                                :segment_text, 1, :locator
                            )
                            """
                        ),
                        {
                            "segment_id": segment_id,
                            "run_id": f"run-{candidate_id}",
                            "sequence": len(candidate_id),
                            "segment_text": f"Source segment for {candidate_id}",
                            "locator": "page 1",
                        },
                    )
                    candidate_repository.add(
                        ProvisionCandidate(
                            id=candidate_id,
                            document_id="document-1",
                            artifact_id="artifact-1",
                            extraction_segment_id=segment_id,
                            text=f"Candidate text for {candidate_id}",
                            locator="page 1",
                        )
                    )

                # Multiple exact source spans from one extraction segment are valid.
                session.execute(
                    text(
                        """
                        INSERT INTO extraction_runs (
                            id, artifact_id, input_checksum_sha256, extractor,
                            extractor_version, extracted_at, ocr_used
                        ) VALUES (
                            'run-shared', 'artifact-1', :checksum, 'integration-extractor',
                            '1', :extracted_at, false
                        )
                        """
                    ),
                    {
                        "checksum": "c" * 64,
                        "extracted_at": datetime(2026, 12, 1, tzinfo=UTC),
                    },
                )
                session.execute(
                    text(
                        """
                        INSERT INTO extraction_segments (
                            id, artifact_id, extraction_id, sequence, text, page_number, locator
                        ) VALUES (
                            'segment-shared', 'artifact-1', 'run-shared', 99,
                            'First provision. Second provision.', 1, 'page 1'
                        )
                        """
                    )
                )
                candidate_repository.add(
                    ProvisionCandidate(
                        id="candidate-shared-a",
                        document_id="document-1",
                        artifact_id="artifact-1",
                        extraction_segment_id="segment-shared",
                        text="First provision.",
                        locator="page 1",
                        source_start=0,
                        source_end=16,
                    )
                )
                candidate_repository.add(
                    ProvisionCandidate(
                        id="candidate-shared-b",
                        document_id="document-1",
                        artifact_id="artifact-1",
                        extraction_segment_id="segment-shared",
                        text="Second provision.",
                        locator="page 1",
                        source_start=17,
                        source_end=34,
                    )
                )
                session.commit()

                shared_candidates = [
                    item
                    for item in candidate_repository.list_for_document("document-1")
                    if item.extraction_segment_id == "segment-shared"
                ]
                assert [item.id for item in shared_candidates] == [
                    "candidate-shared-a",
                    "candidate-shared-b",
                ]
                assert [
                    (item.source_start, item.source_end) for item in shared_candidates
                ] == [(0, 16), (17, 34)]

                listed = candidate_repository.list_for_document("document-1")
                assert [item.id for item in listed] == [
                    "candidate-a",
                    "candidate-b",
                    "candidate-c",
                    "candidate-shared-a",
                    "candidate-shared-b",
                ]
                assert [
                    item.id
                    for item in candidate_repository.list_for_document(
                        "document-1", limit=1, offset=1
                    )
                ] == ["candidate-b"]
                assert candidate_repository.list_for_document("missing-document") == []

                review_time = datetime(2026, 12, 2, tzinfo=UTC)
                review_repository.add(
                    "candidate-a",
                    "reviewer-1",
                    ProvisionCandidateStatus.REVIEWED,
                    "Source text checked",
                    review_time,
                )
                review_repository.add(
                    "candidate-a",
                    "reviewer-2",
                    ProvisionCandidateStatus.ACCEPTED,
                    "Candidate accepted for downstream human workflow",
                    datetime(2026, 12, 3, tzinfo=UTC),
                )
                session.commit()

                history = review_repository.list_for_candidate("candidate-a")
                assert [item.reviewer_reference for item in history] == [
                    "reviewer-1",
                    "reviewer-2",
                ]
                assert [item.decision for item in history] == [
                    ProvisionCandidateStatus.REVIEWED,
                    ProvisionCandidateStatus.ACCEPTED,
                ]
                assert history[0].reason == "Source text checked"
                assert review_repository.list_for_candidate("candidate-b") == []
                assert len(
                    review_repository.list_for_candidate(
                        "candidate-a", limit=1, offset=1
                    )
                ) == 1
    finally:
        with engine.begin() as connection:
            connection.execute(text(f"DROP SCHEMA IF EXISTS {quoted_schema} CASCADE"))
        engine.dispose()
