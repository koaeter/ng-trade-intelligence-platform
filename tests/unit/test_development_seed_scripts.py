"""Tests for the controlled development seed scripts."""

from sqlalchemy import inspect

from scripts import seed_master_data, seed_regulatory_fixture


class InMemorySession:
    """Small Session-compatible store for deterministic seed-script tests."""

    def __init__(self) -> None:
        self.records: dict[tuple[type, object], object] = {}
        self.commits = 0

    def __enter__(self):
        return self

    def __exit__(self, *_args) -> None:
        return None

    def get(self, model: type, identity: object):
        key = identity if isinstance(identity, tuple) else (identity,)
        return self.records.get((model, key))

    def add(self, instance: object) -> None:
        mapper = inspect(instance).mapper
        identity = tuple(getattr(instance, column.key) for column in mapper.primary_key)
        self.records[(type(instance), identity)] = instance

    def flush(self) -> None:
        return None

    def commit(self) -> None:
        self.commits += 1


def test_master_data_seed_is_repeatable(monkeypatch) -> None:
    session = InMemorySession()
    monkeypatch.setattr(seed_master_data, "SessionFactory", lambda: session)

    seed_master_data.seed()
    first_count = len(session.records)
    seed_master_data.seed()

    assert first_count == 11
    assert len(session.records) == first_count
    assert session.commits == 2


def test_regulatory_fixture_requires_master_data(monkeypatch) -> None:
    session = InMemorySession()
    monkeypatch.setattr(seed_regulatory_fixture, "SessionFactory", lambda: session)

    try:
        seed_regulatory_fixture.seed()
    except RuntimeError as exc:
        assert str(exc) == "Run seed_master_data.py before the regulatory fixture."
    else:
        raise AssertionError("The fixture must require the master-data seed.")

    assert session.commits == 0


def test_regulatory_fixture_seeds_non_authoritative_records(monkeypatch) -> None:
    session = InMemorySession()
    monkeypatch.setattr(seed_master_data, "SessionFactory", lambda: session)
    monkeypatch.setattr(seed_regulatory_fixture, "SessionFactory", lambda: session)

    seed_master_data.seed()
    seed_regulatory_fixture.seed()

    from infrastructure.database.models import (
        DocumentModel,
        EvidenceModel,
        ProvisionModel,
        RequirementModel,
        SourceModel,
    )

    assert session.get(SourceModel, "development-regulatory-fixture") is not None
    assert session.get(DocumentModel, "development-export-guideline") is not None
    assert session.get(ProvisionModel, "DEV-4.2") is not None
    assert session.get(EvidenceModel, "evidence-dev-001") is not None
    assert session.get(RequirementModel, "dev-export-document-requirement") is not None
    assert session.commits == 2
