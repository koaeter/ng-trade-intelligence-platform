from datetime import UTC, datetime, timedelta

import pytest

from packages.application.source.extract_provision_candidates import (
    ExtractProvisionCandidates,
)
from packages.domain.source.artifacts import ArtifactKind, ArtifactProcessingState, SourceArtifact
from packages.domain.source.extraction import ExtractionRun, ExtractionSegment
from packages.application.source.provision_extraction import ProvisionCandidateExtractor
from packages.domain.source.models import Document, Source, SourceStatus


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
    source_repository = Sources(source)
    service = ExtractProvisionCandidates(
        Artifacts(artifact),
        Documents(document),
        source_repository,
        Runs([old_run, latest_run]),
        Segments(segments),
        candidates,
    )
    return service, candidates, source_repository


def test_provision_candidates_are_persisted_from_latest_extraction_run():
    service, candidates, source = workflow()

    result = service.execute("artifact-1")

    assert result.extraction_run_id == "run-latest"
    assert len(result.candidates) == 1
    candidate = result.candidates[0]
    assert candidate.id.startswith("cand:")
    assert candidate.document_id == "document-1"
    assert candidate.artifact_id == "artifact-1"
    assert candidate.extraction_segment_id == "run-latest:segment:0"
    assert candidate.locator == "page=3;segment_chars=0-39"
    assert candidate.source_start == 0
    assert candidate.source_end == 39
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



def test_structural_segmentation_preserves_exact_paragraph_and_list_text():
    text = (
        "Application procedure\\n\\n"
        "1. Apply three weeks before export.\\n"
        "Provide the exporter details.\\n\\n"
        "(i) Submit the NXP.\\n"
        "(ii) Submit the invoice."
    )
    segment = ExtractionSegment(
        "run:segment:0",
        "artifact-1",
        0,
        text,
        page_number=1,
        locator="page=1",
        extraction_id="run",
    )

    candidates = ProvisionCandidateExtractor().extract("document-1", [segment])

    assert [candidate.text for candidate in candidates] == [
        "Application procedure",
        "1. Apply three weeks before export.\\nProvide the exporter details.",
        "(i) Submit the NXP.",
        "(ii) Submit the invoice.",
    ]
    for candidate in candidates:
        assert text[candidate.source_start : candidate.source_end] == candidate.text
        assert candidate.extraction_segment_id == segment.id
        assert candidate.locator.endswith(
            f"segment_chars={candidate.source_start}-{candidate.source_end}"
        )
        assert candidate.candidate_type == "UNCLASSIFIED"


def test_structural_candidate_ids_are_deterministic_and_page_local():
    first = ExtractionSegment(
        "run:segment:0", "artifact-1", 0,
        "1. First page item.", page_number=1, locator="page=1", extraction_id="run",
    )
    second = ExtractionSegment(
        "run:segment:1", "artifact-1", 1,
        "(ii) Continued on next page.", page_number=2, locator="page=2", extraction_id="run",
    )
    extractor = ProvisionCandidateExtractor()

    first_pass = extractor.extract("document-1", [first, second])
    second_pass = extractor.extract("document-1", [second, first])

    assert first_pass == second_pass
    assert len(first_pass) == 2
    assert first_pass[0].extraction_segment_id == first.id
    assert first_pass[1].extraction_segment_id == second.id
    assert first_pass[0].id != first_pass[1].id


def test_sentence_punctuation_does_not_create_candidate_boundaries():
    segment = ExtractionSegment(
        "run:segment:0", "artifact-1", 0,
        "The exporter shall apply. The authority may inspect. A certificate follows.",
        extraction_id="run",
    )

    candidates = ProvisionCandidateExtractor().extract("document-1", [segment])

    assert len(candidates) == 1
    assert candidates[0].text == segment.text


def test_empty_or_whitespace_segments_produce_no_candidates():
    segments = [
        ExtractionSegment("s0", "artifact-1", 0, "  \\n \\t", extraction_id="run"),
        ExtractionSegment("s1", "artifact-1", 1, "", extraction_id="run"),
    ]

    assert ProvisionCandidateExtractor().extract("document-1", segments) == []
