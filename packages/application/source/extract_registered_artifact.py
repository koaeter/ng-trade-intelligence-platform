"""Persist extracted text and provenance for a previously acquired artifact."""

from dataclasses import dataclass

from packages.application.source.artifact_repositories import (
    ExtractedTextRepository,
    SourceArtifactRepository,
)
from packages.application.source.document_extraction import (
    ExtractedTextService,
    ExtractionResult,
)
from packages.application.source.extraction_repositories import (
    ExtractionRunRepository,
    ExtractionSegmentRepository,
)
from packages.application.source.lifecycle import SourceLifecycleService
from packages.application.source.repositories import SourceRepository
from packages.domain.source.artifacts import ArtifactProcessingState, ExtractedText
from packages.domain.source.extraction import ExtractionRun, ExtractionSegment
from packages.domain.source.models import SourceStatus


@dataclass(frozen=True)
class PersistedExtraction:
    result: ExtractionResult
    extracted_text: ExtractedText
    extraction_run: ExtractionRun
    segments: tuple[ExtractionSegment, ...]


class ExtractRegisteredArtifact:
    """Run one initial extraction and persist its immutable provenance.

    Re-extraction/version comparison is handled by the dedicated extraction
    comparison workflow. This service intentionally processes ACQUIRED
    artifacts only once.
    """

    def __init__(
        self,
        artifacts: SourceArtifactRepository,
        sources: SourceRepository,
        extracted_texts: ExtractedTextRepository,
        extraction_runs: ExtractionRunRepository,
        extraction_segments: ExtractionSegmentRepository,
        extraction_service: ExtractedTextService,
    ) -> None:
        self.artifacts = artifacts
        self.sources = sources
        self.extracted_texts = extracted_texts
        self.extraction_runs = extraction_runs
        self.extraction_segments = extraction_segments
        self.extraction_service = extraction_service

    def execute(self, artifact_id: str) -> PersistedExtraction:
        artifact = self.artifacts.get(artifact_id)
        if artifact is None:
            raise ValueError("Source artifact does not exist")
        if artifact.processing_state is not ArtifactProcessingState.ACQUIRED:
            raise ValueError("Only acquired artifacts can enter initial extraction")
        if self.extracted_texts.get(artifact_id) is not None:
            raise ValueError("Source artifact already has extracted text")
        if self.extraction_runs.list_for_artifact(artifact_id, limit=1):
            raise ValueError("Source artifact already has an extraction run")

        source = self.sources.get(artifact.source_id)
        if source is None:
            raise ValueError("Source artifact source does not exist")

        result = self.extraction_service.extract(artifact)
        extracted_text = self.extraction_service.to_domain(result)
        extraction_run = self.extraction_service.to_extraction_run(result, artifact)
        segments = self.extraction_service.to_segments(result)

        self.extracted_texts.add(extracted_text)
        self.extraction_runs.add(extraction_run)
        for segment in segments:
            self.extraction_segments.add(segment)
        self.artifacts.set_processing_state(
            artifact_id,
            ArtifactProcessingState.EXTRACTED,
        )
        if source.status is SourceStatus.ACQUIRED:
            self.sources.update(
                SourceLifecycleService().transition(source, SourceStatus.EXTRACTED)
            )

        return PersistedExtraction(
            result=result,
            extracted_text=extracted_text,
            extraction_run=extraction_run,
            segments=segments,
        )
