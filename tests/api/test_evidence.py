import apps.api.evidence as api
from packages.domain.evidence.models import Evidence


def test_list_evidence_applies_limit_and_offset(monkeypatch) -> None:
    evidence_items = [
        Evidence(
            id="evidence-a",
            evidence_type="SOURCE_EXCERPT",
            source_id="source-1",
            locator="page-1",
            excerpt="First excerpt.",
            verified=False,
        ),
        Evidence(
            id="evidence-b",
            evidence_type="SOURCE_EXCERPT",
            source_id="source-1",
            locator="page-2",
            excerpt="Second excerpt.",
            verified=True,
            document_id="document-1",
            provision_id="provision-1",
        ),
    ]

    class Repository:
        def __init__(self, session):
            self.session = session

        def list_all(self, limit=None, offset=0):
            return evidence_items[offset : offset + limit if limit is not None else None]

    monkeypatch.setattr(api, "SqlAlchemyEvidenceRepository", Repository)

    response = api.list_evidence(session=object(), limit=1, offset=1)

    assert [item.id for item in response] == ["evidence-b"]
    assert response[0].verified is True
    assert response[0].provision_id == "provision-1"
