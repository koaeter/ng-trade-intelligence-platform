from datetime import datetime, timezone

import pytest

from packages.application.source.registered_document_ingestion import (
    IngestRegisteredDocument,
)
from packages.domain.source.artifacts import ArtifactKind, SourceArtifact
from packages.domain.source.models import Document, Source


class SourceRepository:
    def __init__(self, source):
        self.source = source

    def get(self, source_id):
        return self.source if self.source.id == source_id else None


class DocumentRepository:
    def __init__(self, document):
        self.document = document

    def get(self, document_id):
        return self.document if self.document.id == document_id else None


class Acquisition:
    def __init__(self):
        self.calls = []

    def acquire(self, source_id, fetcher, user_agent=None):
        self.calls.append((source_id, fetcher, user_agent))
        return (
            type(
                "Response",
                (),
                {
                    "url": "https://nepc.gov.ng/export-documents/",
                    "content_type": "text/html",
                    "body": b"Official export procedure",
                },
            )(),
            "acquisition-event-1",
        )


class Ingestion:
    def __init__(self, artifact):
        self.artifact = artifact
        self.calls = []

    def ingest(
        self,
        source_id,
        document_id,
        storage_key,
        response,
        acquisition_event_id=None,
    ):
        self.calls.append(
            (source_id, document_id, storage_key, response, acquisition_event_id)
        )
        return self.artifact


def source():
    return Source(
        "nepc-export-documents",
        "NEPC Export Documents",
        "NEPC",
        "OFFICIAL_PROCEDURE",
        "ng",
        "https://nepc.gov.ng/export-documents/",
        endpoint_id="nepc-documents",
    )


def document(source_id="nepc-export-documents"):
    return Document("doc-nepc-export-documents", source_id, "Export procedures", "GUIDANCE")


def artifact():
    return SourceArtifact(
        "artifact-1",
        "nepc-export-documents",
        "doc-nepc-export-documents",
        ArtifactKind.HTML,
        "nepc-export-documents/doc-nepc-export-documents.html",
        "a" * 64,
        datetime.now(timezone.utc),
        "text/html",
    )


def test_registered_document_ingestion_connects_acquisition_to_artifact_storage():
    acquisition = Acquisition()
    ingestion = Ingestion(artifact())
    fetcher = object()
    service = IngestRegisteredDocument(
        SourceRepository(source()),
        DocumentRepository(document()),
        acquisition,
        ingestion,
    )

    result = service.execute(
        "nepc-export-documents",
        "doc-nepc-export-documents",
        "nepc-export-documents/doc-nepc-export-documents.html",
        fetcher,
        user_agent="trade-platform-test",
    )

    assert result.source_id == "nepc-export-documents"
    assert result.document_id == "doc-nepc-export-documents"
    assert result.acquisition_event_id == "acquisition-event-1"
    assert result.artifact == artifact() or result.artifact.id == "artifact-1"
    assert acquisition.calls == [
        ("nepc-export-documents", fetcher, "trade-platform-test")
    ]
    assert ingestion.calls[0][0:3] == (
        "nepc-export-documents",
        "doc-nepc-export-documents",
        "nepc-export-documents/doc-nepc-export-documents.html",
    )
    assert ingestion.calls[0][4] == "acquisition-event-1"


def test_registered_document_ingestion_rejects_document_from_another_source():
    acquisition = Acquisition()
    ingestion = Ingestion(artifact())
    service = IngestRegisteredDocument(
        SourceRepository(source()),
        DocumentRepository(document("another-source")),
        acquisition,
        ingestion,
    )

    with pytest.raises(ValueError, match="does not belong"):
        service.execute(
            "nepc-export-documents",
            "doc-nepc-export-documents",
            "nepc-export-documents/document.html",
            object(),
        )

    assert acquisition.calls == []
    assert ingestion.calls == []


def test_registered_document_ingestion_rejects_missing_source_or_document():
    acquisition = Acquisition()
    ingestion = Ingestion(artifact())
    service = IngestRegisteredDocument(
        SourceRepository(source()),
        DocumentRepository(document()),
        acquisition,
        ingestion,
    )

    with pytest.raises(ValueError, match="Source does not exist"):
        service.execute("missing-source", "doc-nepc-export-documents", "x", object())

    with pytest.raises(ValueError, match="Document does not exist"):
        service.execute("nepc-export-documents", "missing-document", "x", object())

    assert acquisition.calls == []
    assert ingestion.calls == []
