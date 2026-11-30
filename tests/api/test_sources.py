from packages.domain.source.models import Source, SourceStatus

import apps.api.sources as api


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
