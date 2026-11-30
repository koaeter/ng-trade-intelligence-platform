import apps.api.provisions as api
from packages.domain.source.models import Provision


def test_list_provisions_applies_limit_and_offset(monkeypatch) -> None:
    provisions = [
        Provision(
            id="provision-a",
            document_id="document-1",
            locator="section-1",
            text="First provision text.",
            provision_type="REQUIREMENT",
        ),
        Provision(
            id="provision-b",
            document_id="document-1",
            locator="section-2",
            text="Second provision text.",
            provision_type="PROCEDURE",
        ),
    ]

    class Repository:
        def __init__(self, session):
            self.session = session

        def list_all(self, limit=None, offset=0):
            return provisions[offset : offset + limit if limit is not None else None]

    monkeypatch.setattr(api, "SqlAlchemyProvisionRepository", Repository)

    response = api.list_provisions(session=object(), limit=1, offset=1)

    assert [item.id for item in response] == ["provision-b"]
    assert response[0].locator == "section-2"
    assert response[0].text == "Second provision text."
