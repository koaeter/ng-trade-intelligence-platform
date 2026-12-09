"""Persist reviewable provision candidates from immutable extraction segments."""

from dataclasses import dataclass

from packages.application.source.extraction_repositories import (
    ExtractionRunRepository,
    ExtractionSegmentRepository,
)
from packages.application.source.provision_candidate_repositories import (
    ProvisionCandidateRepository,
)
from packages.application.source.provision_extraction import ProvisionCandidateExtractor
from packages.application.source.artifact_repositories import SourceArtifactRepository
from packages.application.source.repositories import (
    DocumentRepository,
    SourceRepository,
)
from packages.application.source.lifecycle import SourceLifecycleService
from packages.application.source.artifact_repositories import SourceArtifactRepository
from packages.domain.source.artifacts import ArtifactProcessingState
from packages.domain.source.extraction import ExtractionRun
from packages.domain.source.models import SourceStatus
from packages.domain.source.provision_candidates import ProvisionCandidate


@dataclass(frozen=True)
class PersistedProvisionCandidates:
    extraction_run_id: str
    candidates: tuple[ProvisionCandidate, ...]


class ExtractProvisionCandidates:
    """Create idempotent, unclassified candidates from one artifact's latest run."""

    def __init__(
        self,
        artifacts: SourceArtifactRepository,
        documents: DocumentRepository,
        sources: SourceRepository,
        extraction_runs: ExtractionRunRepository,
        extraction_segments: ExtractionSegmentRepository,
        candidates: ProvisionCandidateRepository,
        extractor: ProvisionCandidateExtractor | None = None,
    ) -> None:
        self.artifacts = artifacts
        self.documents = documents
        self.sources = sources
        self.extraction_runs = extraction_runs
        self.extraction_segments = extraction_segments
        self.candidates = candidates
        self.extractor = extractor or ProvisionCandidateExtractor()

    def execute(self, artifact_id: str) -> PersistedProvisionCandidates:
        artifact = self.artifacts.get(artifact_id)
        if artifact is None:
            raise ValueError("Source artifact does not exist")
        if artifact.processing_state is not ArtifactProcessingState.EXTRACTED:
            raise ValueError("Only extracted artifacts can produce provision candidates")

        document = self.documents.get(artifact.document_id)
        if document is None:
            raise ValueError("Source artifact document does not exist")
        if document.source_id != artifact.source_id:
            raise ValueError("Source artifact does not belong to its document's source")

        runs = self.extraction_runs.list_for_artifact(artifact_id)
        if not runs:
            raise ValueError("Source artifact has no persisted extraction run")
        latest_run: ExtractionRun = max(runs, key=lambda item: (item.extracted_at, item.id))
        segments = self.extraction_segments.list_for_extraction(latest_run.id)
        if any(
            segment.artifact_id != artifact_id or segment.extraction_id != latest_run.id
            for segment in segments
        ):
            raise ValueError("Extraction segments do not match the selected artifact run")

        source = self.sources.get(document.source_id)
        if source is None:
            raise ValueError("Document source does not exist")
        if source.status not in {SourceStatus.EXTRACTED, SourceStatus.CANDIDATE}:
            raise ValueError("Source is not ready for provision candidate extraction")

        proposed = self.extractor.extract(document.id, segments)
        persisted: list[ProvisionCandidate] = []
        for candidate in proposed:
            existing = self.candidates.get(candidate.id)
            if existing is not None:
                if existing != candidate:
                    raise ValueError("Existing provision candidate conflicts with extraction")
                persisted.append(existing)
                continue
            self.candidates.add(candidate)
            persisted.append(candidate)

        if persisted and source.status is SourceStatus.EXTRACTED:
            self.sources.update(
                SourceLifecycleService().transition(source, SourceStatus.CANDIDATE)
            )

        return PersistedProvisionCandidates(
            extraction_run_id=latest_run.id,
            candidates=tuple(persisted),
        )
