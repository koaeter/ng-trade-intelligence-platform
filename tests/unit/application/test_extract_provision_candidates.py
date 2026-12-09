from datetime import UTC, datetime, timedelta

import pytest

from packages.application.source.extract_provision_candidates import (
    ExtractProvisionCandidates,
)
from packages.domain.source.artifacts import ArtifactKind, ArtifactProcessingState, SourceArtifact
from packages.domain.source.extraction import ExtractionRun, ExtractionSegment
from packages.domain.source.models import Document, Source, SourceStatus
from packages.domain.source.provision_candidates import ProvisionCandidate


class Artifacts:
    def __init__(self, artifact):
        self.value = artifact

    def get(self, artifact_id):
        return self.value if self.value.id == artifact_id else None


class Documents:
    def __init__(self, document):
        self.value = document

    def get(self, document_id):
        return self.value if self.value.id == document_id else None


class Sources:
    def __init__(self, source):
        self.value = source
        self.updated = None

    def get(self, source_id):
        return self.value if self.value.id == source_id else None

    def update(self, source):
        self.updated = source
        self.value = source


class Runs:
    def __init__(self, runs):
        self.runs = runs

    def list_for_artifact(self, artifact_id, limit=None):
        return [item for item in self.runs if item.artifact_id == artifact_id]


class Segments:
    def __init__(self, segments):
        self.segments = segments

    def list_for_extraction(self, extraction_id, limit=None):
        return [item for item in self.segments if item.extraction_id == extraction_id]


class Candidates:
    def __init__(self):
        self.items = {}

    def get(self, candidate_id):
        return self.items.get(candidate_id)

    def add(self, candidate):
        self.items[candidate.id] = candidate

    def list_for_document(self, document_id):
        return [item for item in self.items.values() if item.document_id == document_id]

    def set_status(self, candidate_id, status):
        raise NotImplementedError


def fixture(artifact_state=ArtifactProcessingState.EXTRACTED, source_status=SourceStatus.EXTRACTED):
    now = datetime.now(UTC)
    artifact = SourceArtifact(
        "artifact-1", "source-1", "document-1", ArtifactKind.PDF,
        "source-1/document-1.pdf", "a" * 64, now,
        processing_state=artifact_state,
    )
    document = Document("document-1", "source-1", "Export requirements", "GUIDANCE")
    source = Source(
        "source-1", "Authority source", "Authority", "OFFICIAL",
        "ng", "https://example.gov", source_status,
    )
    old_run = ExtractionRun(
        "run-old", "artifact-1", None, "a" * 64, "pdf", "1",
        now - timedelta(days=1),
    )
    latest_run = ExtractionRun(
        "run-latest", "artifact-1", None, "a" * 64, "pdf", "1", now,
    )
    segments = [
        ExtractionSegment(
            "run-latest:segment:0", "artifact-1", 0,
            "An exporter must obtain a certificate.", page_number=3,
            locator="page=3", extraction_id="run-latest",
        ),
        ExtractionSegment(
            "run-latest:segment:1", "artifact-1", 1,
            " ", extraction_id="run-latest",
        ),
    ]
    return artifact, document, source, old_run, latest_run, segments


def workflow(state=ArtifactProcessingState.EXTRACTED, source_status=SourceStatus.EXTRACTED):
    artifact, document, source, old_run, latest_run, segments = fixture(state, source_status)
    candidates = Candidates()
    service = ExtractProvisionCandidates(
        Artifacts(artifact),
        Documents(document),
        Sources(source),
        Runs([old_run, latest_run]),
        Segments(segments),
        candidates,
    )
    return service, candidates, source


def test_provision_candidates_are_persisted_from_latest_extraction_run():
    service, candidates, source = workflow()

    result = service.execute("artifact-1")

    assert result.extraction_run_id == "run-latest"
    assert len(result.candidates) == 1
    candidate = result.candidates[0]
    assert candidate.id == "run-latest:segment:0:candidate"
    assert candidate.document_id == "document-1"
    assert candidate.artifact_id == "artifact-1"
    assert candidate.extraction_segment_id == "run-latest:segment:0"
    assert candidate.locator == "page=3"
    assert candidate.candidate_type == "UNCLASSIFIED"
    assert candidates.items == {candidate.id: candidate}
    assert source.updated.status is SourceStatus.CANDIDATE


def test_candidate_persistence_is_idempotent():
    service, candidates, _ = workflow()

    first = service.execute("artifact-1")
    second = service.execute("artifact-1")

    assert first == second
    assert len(candidates.items) == 1


def test_candidate_extraction_rejects_artifacts_outside_extracted_state():
    service, candidates, source = workflow(ArtifactProcessingState.ACQUIRED)

    with pytest.raises(ValueError, match="Only extracted artifacts"):
        service.execute("artifact-1")

    assert candidates.items == {}
    assert source.updated is None


def test_candidate_extraction_rejects_source_document_mismatch():
    artifact, _, source, old_run, latest_run, segments = fixture()
    mismatched_document = Document(
        "document-1", "another-source", "Export requirements", "GUIDANCE"
    )
    service = ExtractProvisionCandidates(
        Artifacts(artifact),
        Documents(mismatched_document),
        Sources(source),
        Runs([old_run, latest_run]),
        Segments(segments),
        Candidates(),
    )

    with pytest.raises(ValueError, match="does not belong"):
        service.execute("artifact-1")


def test_candidate_extraction_rejects_segments_from_another_artifact_or_run():
    artifact, document, source, old_run, latest_run, segments = fixture()
    invalid = ExtractionSegment(
        "other:segment:0", "another-artifact", 0,
        "Not from this artifact", extraction_id="run-latest",
    )
    service = ExtractProvisionCandidates(
        Artifacts(artifact),
        Documents(document),
        Sources(source),
        Runs([old_run, latest_run]),
        Segments([*segments, invalid]),
        Candidates(),
    )

    with pytest.raises(ValueError, match="do not match"):
        service.execute("artifact-1")



def test_candidate_extraction_requires_source_in_extracted_or_candidate_state():
    service, candidates, source = workflow(source_status=SourceStatus.ACQUIRED)

    with pytest.raises(ValueError, match="not ready for provision candidate extraction"):
        service.execute("artifact-1")

    assert candidates.items == {}
    assert source.updated is None
