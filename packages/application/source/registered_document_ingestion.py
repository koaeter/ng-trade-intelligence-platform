"""Coordinate registered-source acquisition with document artifact ingestion."""

from dataclasses import dataclass

from packages.application.source.repositories import DocumentRepository, SourceRepository
from packages.application.source.source_acquisition import (
    RegisteredSourceAcquisitionService,
    SourceFetcher,
)
from packages.application.source.source_ingestion import SourceIngestionService
from packages.domain.source.artifacts import SourceArtifact


@dataclass(frozen=True)
class RegisteredDocumentIngestionResult:
    source_id: str
    document_id: str
    acquisition_event_id: str
    artifact: SourceArtifact


class IngestRegisteredDocument:
    """Acquire one registered document and persist its immutable source artifact.

    This service does not extract or publish regulatory knowledge. The caller
    retains control of the database unit of work and transaction commit.
    """

    def __init__(
        self,
        sources: SourceRepository,
        documents: DocumentRepository,
        acquisition: RegisteredSourceAcquisitionService,
        ingestion: SourceIngestionService,
    ) -> None:
        self.sources = sources
        self.documents = documents
        self.acquisition = acquisition
        self.ingestion = ingestion

    def execute(
        self,
        source_id: str,
        document_id: str,
        storage_key: str,
        fetcher: SourceFetcher,
        user_agent: str | None = None,
    ) -> RegisteredDocumentIngestionResult:
        source = self.sources.get(source_id)
        if source is None:
            raise ValueError("Source does not exist")
        document = self.documents.get(document_id)
        if document is None:
            raise ValueError("Document does not exist")
        if document.source_id != source.id:
            raise ValueError("Document does not belong to the registered source")

        response, event_id = self.acquisition.acquire(
            source_id=source.id,
            fetcher=fetcher,
            user_agent=user_agent,
        )
        artifact = self.ingestion.ingest(
            source_id=source.id,
            document_id=document.id,
            storage_key=storage_key,
            response=response,
            acquisition_event_id=event_id,
        )
        return RegisteredDocumentIngestionResult(
            source_id=source.id,
            document_id=document.id,
            acquisition_event_id=event_id,
            artifact=artifact,
        )
