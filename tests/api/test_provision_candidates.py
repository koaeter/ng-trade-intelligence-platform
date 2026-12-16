import pytest
from fastapi import HTTPException

import apps.api.provision_candidates as api
from packages.domain.source.models import Document
from packages.domain.source.provision_candidates import ProvisionCandidate


def test_list_provision_candidates_checks_document_and_paginates(monkeypatch):
    candidate = ProvisionCandidate(
        "candidate-1",
        "document-1",
        "artifact-1",
        "run-1:segment:0",
        "An exporter must obtain a certificate.",
        "page=4",
    )

    class Documents:
        def __init__(self, session):
            self.session = session

        def get(self, document_id):
            assert document_id == "document-1"
            return Document("document-1", "source-1", "Export guidance", "GUIDANCE")

    class Candidates:
        def __init__(self, session):
            self.session = session

        def list_for_document(self, document_id, limit=None, offset=0):
            assert document_id == "document-1"
            assert limit == 1
            assert offset == 2
            return [candidate]

    monkeypatch.setattr(api, "SqlAlchemyDocumentRepository", Documents)
    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateRepository", Candidates)

    response = api.list_provision_candidates(
        document_id="document-1",
        session=object(),
        limit=1,
        offset=2,
    )

    assert response[0].id == "candidate-1"
    assert response[0].artifact_id == "artifact-1"
    assert response[0].extraction_segment_id == "run-1:segment:0"
    assert response[0].source_start is None
    assert response[0].source_end is None
    assert response[0].candidate_type == "UNCLASSIFIED"
    assert response[0].status == "EXTRACTED"


def test_list_provision_candidates_returns_404_for_unknown_document(monkeypatch):
    class Documents:
        def __init__(self, session):
            self.session = session

        def get(self, document_id):
            return None

    class Candidates:
        def __init__(self, session):
            raise AssertionError("Candidate repository should not be queried")

    monkeypatch.setattr(api, "SqlAlchemyDocumentRepository", Documents)
    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateRepository", Candidates)

    with pytest.raises(HTTPException) as error:
        api.list_provision_candidates(
            document_id="missing-document",
            session=object(),
            limit=100,
            offset=0,
        )

    assert error.value.status_code == 404


def test_list_provision_candidate_reviews_returns_paginated_history(monkeypatch):
    from datetime import UTC, datetime

    review = type(
        "Review",
        (),
        {
            "id": "review-1",
            "candidate_id": "candidate-1",
            "reviewer_reference": "reviewer-1",
            "decision": type("Decision", (), {"value": "REVIEWED"})(),
            "reason": "Checked source wording",
            "reviewed_at": datetime(2026, 12, 9, tzinfo=UTC),
        },
    )()

    class Candidates:
        def __init__(self, session):
            pass

        def get(self, candidate_id):
            assert candidate_id == "candidate-1"
            return object()

    class Reviews:
        def __init__(self, session):
            pass

        def list_for_candidate(self, candidate_id, limit=None, offset=0):
            assert candidate_id == "candidate-1"
            assert limit == 1
            assert offset == 2
            return [review]

    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateRepository", Candidates)
    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateReviewRepository", Reviews)

    response = api.list_provision_candidate_reviews(
        candidate_id="candidate-1",
        session=object(),
        limit=1,
        offset=2,
    )

    assert response[0].id == "review-1"
    assert response[0].decision == "REVIEWED"
    assert response[0].reason == "Checked source wording"


def test_list_provision_candidate_reviews_returns_404_for_unknown_candidate(monkeypatch):
    class Candidates:
        def __init__(self, session):
            pass

        def get(self, candidate_id):
            return None

    class Reviews:
        def __init__(self, session):
            raise AssertionError("Review repository should not be queried")

    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateRepository", Candidates)
    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateReviewRepository", Reviews)

    with pytest.raises(HTTPException) as error:
        api.list_provision_candidate_reviews(
            candidate_id="missing-candidate",
            session=object(),
            limit=100,
            offset=0,
        )

    assert error.value.status_code == 404


def test_get_provision_candidate_review_package_assembles_verified_provenance(monkeypatch):
    from datetime import UTC, date, datetime
    from types import SimpleNamespace

    import infrastructure.database.repositories as repositories
    from packages.domain.source.artifacts import ArtifactKind, ArtifactProcessingState
    from packages.domain.source.models import SourceStatus
    from packages.domain.source.provision_candidates import ProvisionCandidateStatus

    candidate_text = "An exporter must obtain a certificate."
    segment_text = f"Intro paragraph. {candidate_text} Closing."
    candidate_start = len("Intro paragraph. ")
    candidate_end = candidate_start + len(candidate_text)
    candidate = ProvisionCandidate(
        "candidate-1", "document-1", "artifact-1", "segment-1",
        candidate_text, f"page=2;segment_chars={candidate_start}-{candidate_end}",
        source_start=candidate_start, source_end=candidate_end,
    )
    source = SimpleNamespace(
        id="source-1", name="NAFDAC guidance", organization="NAFDAC",
        source_type="OFFICIAL_GUIDELINE", jurisdiction="ng",
        official_url="https://example.gov.ng/guideline.pdf",
        status=SourceStatus.CANDIDATE,
    )
    document = Document(
        "document-1", "source-1", "Export guidance", "GUIDELINE",
        date(2026, 1, 1), None, None, "UNSPECIFIED",
    )
    acquired_at = datetime(2026, 12, 1, tzinfo=UTC)
    artifact = SimpleNamespace(
        id="artifact-1", source_id="source-1", document_id="document-1",
        kind=ArtifactKind.PDF, checksum_sha256="a" * 64, acquired_at=acquired_at,
        mime_type="application/pdf", original_filename="guideline.pdf",
        processing_state=ArtifactProcessingState.EXTRACTED,
        acquisition_event_id="acquisition-1",
    )
    extraction = SimpleNamespace(
        id="run-1", artifact_id="artifact-1", input_checksum_sha256="a" * 64,
        extractor="pypdf-extractor", extractor_version="1",
        extracted_at=acquired_at, ocr_used=False,
    )
    segment = SimpleNamespace(
        id="segment-1", artifact_id="artifact-1", extraction_id="run-1",
        sequence=0, text=segment_text, page_number=2, section=None,
        source_start=0, source_end=len(segment_text), locator="page=2",
    )
    review = SimpleNamespace(
        id="review-1", candidate_id="candidate-1", reviewer_reference="reviewer-1",
        decision=ProvisionCandidateStatus.REVIEWED, reason="Checked",
        reviewed_at=acquired_at,
    )

    class Candidates:
        def __init__(self, session): pass
        def get(self, candidate_id): return candidate

    class Documents:
        def __init__(self, session): pass
        def get(self, document_id): return document

    class Sources:
        def __init__(self, session): pass
        def get(self, source_id): return source

    class Artifacts:
        def __init__(self, session): pass
        def get(self, artifact_id): return artifact

    class Segments:
        def __init__(self, session): pass
        def get(self, segment_id): return segment
        def list_for_extraction(self, extraction_id):
            assert extraction_id == "run-1"
            return [segment]

    class Extractions:
        def __init__(self, session): pass
        def get(self, extraction_id): return extraction

    class Reviews:
        def __init__(self, session): pass
        def list_for_candidate(self, candidate_id, limit=None, offset=0):
            assert (candidate_id, limit, offset) == ("candidate-1", 10, 5)
            return [review]

    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateRepository", Candidates)
    monkeypatch.setattr(api, "SqlAlchemyDocumentRepository", Documents)
    monkeypatch.setattr(repositories, "SqlAlchemySourceRepository", Sources)
    monkeypatch.setattr(repositories, "SqlAlchemySourceArtifactRepository", Artifacts)
    monkeypatch.setattr(repositories, "SqlAlchemyExtractionSegmentRepository", Segments)
    monkeypatch.setattr(repositories, "SqlAlchemyExtractionRunRepository", Extractions)
    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateReviewRepository", Reviews)

    response = api.get_provision_candidate_review_package(
        "candidate-1", object(), review_limit=10, review_offset=5
    )

    assert response.candidate.id == "candidate-1"
    assert response.candidate.source_start == candidate_start
    assert response.candidate.source_end == candidate_end
    assert response.segment.text == segment_text
    assert [
        (item.id, item.relationship) for item in response.context_segments
    ] == [("segment-1", "CURRENT")]
    assert response.source.id == "source-1"
    assert response.document.publication_date == date(2026, 1, 1)
    assert response.artifact.checksum_sha256 == "a" * 64
    assert response.extraction.extractor == "pypdf-extractor"
    assert response.segment.page_number == 2
    assert response.reviews[0].decision == "REVIEWED"


def test_get_provision_candidate_review_package_rejects_mismatched_segment(monkeypatch):
    from types import SimpleNamespace

    import infrastructure.database.repositories as repositories
    from packages.domain.source.provision_candidates import ProvisionCandidate

    candidate = ProvisionCandidate(
        "candidate-1", "document-1", "artifact-1", "segment-1",
        "Candidate text", "page=1",
    )

    class Candidates:
        def __init__(self, session): pass
        def get(self, candidate_id): return candidate

    class Documents:
        def __init__(self, session): pass
        def get(self, document_id):
            return Document("document-1", "source-1", "Guidance", "GUIDELINE")

    class Sources:
        def __init__(self, session): pass
        def get(self, source_id):
            return SimpleNamespace(id="source-1")

    class Artifacts:
        def __init__(self, session): pass
        def get(self, artifact_id):
            return SimpleNamespace(id="artifact-1", document_id="document-1", source_id="source-1")

    class Segments:
        def __init__(self, session): pass
        def get(self, segment_id):
            return SimpleNamespace(
                id="segment-1", artifact_id="artifact-1", text="Different text",
                locator="page=1", extraction_id="run-1",
            )

    monkeypatch.setattr(api, "SqlAlchemyProvisionCandidateRepository", Candidates)
    monkeypatch.setattr(api, "SqlAlchemyDocumentRepository", Documents)
    monkeypatch.setattr(repositories, "SqlAlchemySourceRepository", Sources)
    monkeypatch.setattr(repositories, "SqlAlchemySourceArtifactRepository", Artifacts)
    monkeypatch.setattr(repositories, "SqlAlchemyExtractionSegmentRepository", Segments)

    with pytest.raises(HTTPException) as error:
        api.get_provision_candidate_review_package("candidate-1", object())

    assert error.value.status_code == 409
    assert "content does not match" in error.value.detail


def test_review_package_reads_real_sqlalchemy_provenance(security_audit_database):
    from datetime import UTC, datetime

    from infrastructure.database.repositories import (
        SqlAlchemyDocumentRepository,
        SqlAlchemyExtractionRunRepository,
        SqlAlchemyExtractionSegmentRepository,
        SqlAlchemyProvisionCandidateRepository,
        SqlAlchemyProvisionCandidateReviewRepository,
        SqlAlchemySourceArtifactRepository,
        SqlAlchemySourceRepository,
    )
    from packages.domain.source.artifacts import (
        ArtifactKind,
        ArtifactProcessingState,
        SourceArtifact,
    )
    from packages.domain.source.extraction import ExtractionRun, ExtractionSegment
    from packages.domain.source.models import Source, SourceStatus
    from packages.domain.source.provision_candidates import (
        ProvisionCandidateStatus,
    )

    session = security_audit_database()
    acquired_at = datetime(2026, 12, 1, tzinfo=UTC)
    source = Source(
        "source-db",
        "NAFDAC guideline",
        "NAFDAC",
        "OFFICIAL_GUIDELINE",
        "ng",
        "https://example.gov.ng/guideline.pdf",
        SourceStatus.CANDIDATE,
    )
    document = Document(
        "document-db",
        source.id,
        "Export guideline",
        "GUIDELINE",
    )
    artifact = SourceArtifact(
        "artifact-db",
        source.id,
        document.id,
        ArtifactKind.PDF,
        "private-storage-key",
        "b" * 64,
        acquired_at,
        "application/pdf",
        "guideline.pdf",
        ArtifactProcessingState.EXTRACTED,
        None,
    )
    extraction = ExtractionRun(
        "run-db",
        artifact.id,
        None,
        artifact.checksum_sha256,
        "pypdf-extractor",
        "1",
        acquired_at,
        False,
    )
    candidate_text = "The exporter shall obtain a certificate."
    parent_text = f"Application procedure. {candidate_text} Supporting documents follow."
    candidate_start = len("Application procedure. ")
    candidate_end = candidate_start + len(candidate_text)
    previous_segment = ExtractionSegment(
        "segment-db-previous",
        artifact.id,
        0,
        "Previous page context.",
        1,
        None,
        0,
        len("Previous page context."),
        "page=1",
        extraction.id,
    )
    segment = ExtractionSegment(
        "segment-db",
        artifact.id,
        1,
        parent_text,
        2,
        None,
        0,
        len(parent_text),
        "page=2",
        extraction.id,
    )
    next_segment = ExtractionSegment(
        "segment-db-next",
        artifact.id,
        2,
        "Following page context.",
        3,
        None,
        0,
        len("Following page context."),
        "page=3",
        extraction.id,
    )
    candidate = ProvisionCandidate(
        "candidate-db",
        document.id,
        artifact.id,
        segment.id,
        candidate_text,
        f"page=2;segment_chars={candidate_start}-{candidate_end}",
        source_start=candidate_start,
        source_end=candidate_end,
    )
    first_candidate = ProvisionCandidate(
        "candidate-db-first",
        document.id,
        artifact.id,
        previous_segment.id,
        previous_segment.text,
        previous_segment.locator,
    )
    last_candidate = ProvisionCandidate(
        "candidate-db-last",
        document.id,
        artifact.id,
        next_segment.id,
        next_segment.text,
        next_segment.locator,
    )

    SqlAlchemySourceRepository(session).add(source)
    SqlAlchemyDocumentRepository(session).add(document)
    SqlAlchemySourceArtifactRepository(session).add(artifact)
    SqlAlchemyExtractionRunRepository(session).add(extraction)
    segment_repository = SqlAlchemyExtractionSegmentRepository(session)
    segment_repository.add(previous_segment)
    segment_repository.add(segment)
    segment_repository.add(next_segment)
    candidate_repository = SqlAlchemyProvisionCandidateRepository(session)
    candidate_repository.add(candidate)
    candidate_repository.add(first_candidate)
    candidate_repository.add(last_candidate)
    SqlAlchemyProvisionCandidateReviewRepository(session).add(
        candidate.id,
        "reviewer-db",
        ProvisionCandidateStatus.REVIEWED,
        "Checked against source",
        acquired_at,
    )
    session.commit()

    response = api.get_provision_candidate_review_package(
        candidate.id, session, review_limit=100, review_offset=0
    )

    assert response.candidate.id == candidate.id
    assert response.source.name == source.name
    assert response.document.title == document.title
    assert response.artifact.checksum_sha256 == artifact.checksum_sha256
    assert response.extraction.input_checksum_sha256 == artifact.checksum_sha256
    assert response.segment.text == segment.text
    assert [
        (item.id, item.relationship, item.page_number)
        for item in response.context_segments
    ] == [
        ("segment-db-previous", "PREVIOUS", 1),
        ("segment-db", "CURRENT", 2),
        ("segment-db-next", "NEXT", 3),
    ]
    assert response.candidate.text == candidate_text
    assert response.candidate.source_start == candidate_start
    assert response.candidate.source_end == candidate_end
    assert response.reviews[0].reviewer_reference == "reviewer-db"
    assert "private-storage-key" not in response.model_dump_json()

    first_response = api.get_provision_candidate_review_package(
        first_candidate.id, session, review_limit=100, review_offset=0
    )
    assert [
        (item.id, item.relationship)
        for item in first_response.context_segments
    ] == [
        (previous_segment.id, "CURRENT"),
        (segment.id, "NEXT"),
    ]

    last_response = api.get_provision_candidate_review_package(
        last_candidate.id, session, review_limit=100, review_offset=0
    )
    assert [
        (item.id, item.relationship)
        for item in last_response.context_segments
    ] == [
        (segment.id, "PREVIOUS"),
        (next_segment.id, "CURRENT"),
    ]

    session.close()
