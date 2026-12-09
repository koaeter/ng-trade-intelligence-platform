from datetime import date

import apps.api.documents as api
from packages.domain.source.models import Document, Provision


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



def test_list_document_provisions_checks_document_and_paginates(monkeypatch) -> None:
    class DocumentRepository:
        def __init__(self, session):
            self.session = session

        def get(self, document_id):
            assert document_id == "document-1"
            return Document("document-1", "source-1", "Guideline", "GUIDELINE")

    class ProvisionRepository:
        def __init__(self, session):
            self.session = session

        def list_for_document(self, document_id, limit=None, offset=0):
            assert document_id == "document-1"
            assert limit == 1
            assert offset == 0
            return [
                Provision(
                    "provision-1",
                    document_id,
                    "section-1",
                    "Fictional provision text.",
                    "REQUIREMENT",
                    "candidate-1",
                )
            ]

    monkeypatch.setattr(api, "SqlAlchemyDocumentRepository", DocumentRepository)
    monkeypatch.setattr(api, "SqlAlchemyProvisionRepository", ProvisionRepository)

    response = api.list_document_provisions(
        "document-1",
        session=object(),
        limit=1,
        offset=0,
    )

    assert response[0].id == "provision-1"
    assert response[0].text == "Fictional provision text."
    assert response[0].candidate_id == "candidate-1"
