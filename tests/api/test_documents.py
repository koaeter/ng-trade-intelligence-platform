from datetime import date

import apps.api.documents as api
from packages.domain.source.models import Document


def test_list_documents_applies_limit_and_offset(monkeypatch) -> None:
    documents = [
        Document(
            id="document-a",
            source_id="source-1",
            title="Document A",
            document_type="GUIDELINE",
            publication_date=date(2026, 1, 1),
        ),
        Document(
            id="document-b",
            source_id="source-1",
            title="Document B",
            document_type="CIRCULAR",
            publication_date=date(2026, 2, 1),
        ),
    ]

    class Repository:
        def __init__(self, session):
            self.session = session

        def list_all(self, limit=None, offset=0):
            return documents[offset : offset + limit if limit is not None else None]

    monkeypatch.setattr(api, "SqlAlchemyDocumentRepository", Repository)

    response = api.list_documents(session=object(), limit=1, offset=1)

    assert [item.id for item in response] == ["document-b"]
    assert response[0].title == "Document B"
    assert response[0].publication_date == date(2026, 2, 1)
