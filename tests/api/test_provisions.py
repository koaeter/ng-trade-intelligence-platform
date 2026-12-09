import apps.api.provisions as api
from packages.domain.evidence.models import Evidence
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
            candidate_id="candidate-1",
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
    assert response[0].candidate_id == "candidate-1"



def test_list_provision_evidence_checks_provision_and_paginates(monkeypatch) -> None:
    class ProvisionRepository:
        def __init__(self, session):
            self.session = session

        def get(self, provision_id):
            assert provision_id == "provision-1"
            return Provision(
                "provision-1",
                "document-1",
                "section-1",
                "Fictional provision text.",
                "REQUIREMENT",
            )

    class EvidenceRepository:
        def __init__(self, session):
            self.session = session

        def list_for_provision(self, provision_id, limit=None, offset=0):
            assert provision_id == "provision-1"
            assert limit == 1
            assert offset == 0
            return [
                Evidence(
                    "evidence-1",
                    "PROVISION",
                    "source-1",
                    "section-1",
                    "Fictional evidence excerpt.",
                    True,
                    "document-1",
                    provision_id,
                )
            ]

    monkeypatch.setattr(api, "SqlAlchemyProvisionRepository", ProvisionRepository)
    monkeypatch.setattr(api, "SqlAlchemyEvidenceRepository", EvidenceRepository)

    response = api.list_provision_evidence(
        "provision-1",
        session=object(),
        limit=1,
        offset=0,
    )

    assert response[0].id == "evidence-1"
    assert response[0].verified is True
