import apps.api.sources as api
from packages.domain.source.models import Document, Source, SourceStatus


def test_list_sources_applies_limit_and_offset(monkeypatch) -> None:
    sources = [
        Source(
            id="source-a",
            name="Source A",
            organization="Test",
            source_type="OFFICIAL",
            status=SourceStatus.REVIEWED,
        ),
        Source(
            id="source-b",
            name="Source B",
            organization="Test",
            source_type="OFFICIAL",
            status=SourceStatus.PUBLISHED,
        ),
    ]

    class Repository:
        def __init__(self, session):
            self.session = session

        def list_all(self, limit=None, offset=0):
            return sources[offset : offset + limit if limit is not None else None]

    monkeypatch.setattr(api, "SqlAlchemySourceRepository", Repository)

    response = api.list_sources(session=object(), limit=1, offset=1)

    assert [item.id for item in response] == ["source-b"]
    assert response[0].status == "PUBLISHED"



def test_list_source_documents_checks_source_and_paginates(monkeypatch) -> None:
    class SourceRepository:
        def __init__(self, session):
            self.session = session

        def get(self, source_id):
            assert source_id == "source-1"
            return Source("source-1", "Source", "Test", "OFFICIAL")

    class DocumentRepository:
        def __init__(self, session):
            self.session = session

        def list_for_source(self, source_id, limit=None, offset=0):
            assert source_id == "source-1"
            assert limit == 1
            assert offset == 0
            return [
                Document(
                    "document-1",
                    source_id,
                    "Guideline",
                    "GUIDELINE",
                )
            ]

    monkeypatch.setattr(api, "SqlAlchemySourceRepository", SourceRepository)
    monkeypatch.setattr(api, "SqlAlchemyDocumentRepository", DocumentRepository)

    response = api.list_source_documents(
        "source-1",
        session=object(),
        limit=1,
        offset=0,
    )

    assert response[0].id == "document-1"
    assert response[0].source_id == "source-1"
