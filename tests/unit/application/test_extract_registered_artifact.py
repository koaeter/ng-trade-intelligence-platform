from datetime import UTC, datetime
from io import BytesIO

import pytest

from packages.application.source.document_extraction import (
    ExtractedTextService,
    TextExtractor,
)
from packages.application.source.extract_registered_artifact import (
    ExtractRegisteredArtifact,
)
from packages.domain.source.artifacts import (
    ArtifactKind,
    ArtifactProcessingState,
    ExtractedText,
    SourceArtifact,
)
from packages.domain.source.extraction import ExtractionRun
from packages.domain.source.models import Source, SourceStatus


class Storage:
    def __init__(self, content):
        self.content = content

    def get(self, key):
        return BytesIO(self.content)


class Sources:
    def __init__(self):
        self.value = Source(
            "source-1",
            "Source",
            "Authority",
            "OFFICIAL",
            status=SourceStatus.ACQUIRED,
        )
        self.updated = None

    def get(self, source_id):
        return self.value if self.value.id == source_id else None

    def update(self, source):
        self.value = source
        self.updated = source


class Artifacts:
    def __init__(self, artifact):
        self.artifact = artifact
        self.updated_state = None

    def get(self, artifact_id):
        return self.artifact if self.artifact.id == artifact_id else None

    def set_processing_state(self, artifact_id, state):
        assert artifact_id == self.artifact.id
        self.updated_state = state


class ExtractedTexts:
    def __init__(self, existing=None):
        self.existing = existing
        self.items = []

    def get(self, artifact_id):
        return self.existing

    def add(self, extracted):
        self.items.append(extracted)


class ExtractionRuns:
    def __init__(self, existing=None):
        self.existing = existing
        self.items = []

    def list_for_artifact(self, artifact_id, limit=None):
        return [self.existing] if self.existing is not None else []

    def add(self, extraction):
        self.items.append(extraction)


class ExtractionSegments:
    def __init__(self):
        self.items = []

    def add(self, segment):
        self.items.append(segment)


def artifact(state=ArtifactProcessingState.ACQUIRED):
    return SourceArtifact(
        "artifact-1",
        "source-1",
        "document-1",
        ArtifactKind.TEXT,
        "source-1/document-1.txt",
        "a" * 64,
        datetime.now(UTC),
        "text/plain",
        processing_state=state,
    )


def service(artifact_value=None, extracted=None, run=None):
    artifacts = Artifacts(artifact_value or artifact())
    extracted_texts = ExtractedTexts(extracted)
    runs = ExtractionRuns(run)
    segments = ExtractionSegments()
    extraction = ExtractedTextService(
        Storage(b"First requirement.\nSecond requirement."),
        [TextExtractor()],
    )
    sources = Sources()
    workflow = ExtractRegisteredArtifact(
        artifacts,
        sources,
        extracted_texts,
        runs,
        segments,
        extraction,
    )
    return workflow, artifacts, extracted_texts, runs, segments, sources


def test_initial_extraction_persists_text_run_segments_and_artifact_state():
    workflow, artifacts, texts, runs, segments, sources = service()

    result = workflow.execute("artifact-1")

    assert result.extracted_text.text == "First requirement.\nSecond requirement."
    assert result.extraction_run.artifact_id == "artifact-1"
    assert len(result.segments) == 2
    assert [item.text for item in segments.items] == [
        "First requirement.",
        "Second requirement.",
    ]
    assert texts.items == [result.extracted_text]
    assert runs.items == [result.extraction_run]
    assert artifacts.updated_state is ArtifactProcessingState.EXTRACTED
    assert sources.updated.status is SourceStatus.EXTRACTED


def test_initial_extraction_rejects_missing_or_already_processed_artifacts():
    workflow, *_ = service()
    with pytest.raises(ValueError, match="does not exist"):
        workflow.execute("missing-artifact")

    extracted = ExtractedText(
        "artifact-1",
        "already extracted",
        "test",
        "1",
        datetime.now(UTC),
    )
    workflow, *_ = service(extracted=extracted)
    with pytest.raises(ValueError, match="already has extracted text"):
        workflow.execute("artifact-1")

    run = ExtractionRun(
        "run-1",
        "artifact-1",
        None,
        "a" * 64,
        "test",
        "1",
        datetime.now(UTC),
    )
    workflow, *_ = service(run=run)
    with pytest.raises(ValueError, match="already has an extraction run"):
        workflow.execute("artifact-1")


def test_initial_extraction_rejects_non_acquired_artifact():
    workflow, *_ = service(artifact(ArtifactProcessingState.EXTRACTED))
    with pytest.raises(ValueError, match="Only acquired artifacts"):
        workflow.execute("artifact-1")
