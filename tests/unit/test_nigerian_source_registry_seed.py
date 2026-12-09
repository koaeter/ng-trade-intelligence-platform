"""Tests for the controlled Nigerian authority/source registry seed."""

from scripts import seed_nigerian_source_registry as seed_module


class Session:
    def __init__(self):
        self.stores = {}
        self.commits = 0

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def commit(self):
        self.commits += 1


class Repository:
    def __init__(self, session, store_name):
        self.store = session.stores.setdefault(store_name, {})

    def get(self, item_id):
        return self.store.get(item_id)

    def add(self, item):
        self.store[item.id] = item


def test_nigerian_registry_seed_is_repeatable_and_preserves_review_boundaries(monkeypatch):
    session = Session()
    monkeypatch.setattr(seed_module, "SessionFactory", lambda: session)
    monkeypatch.setattr(
        seed_module,
        "SqlAlchemyJurisdictionRepository",
        lambda value: Repository(value, "jurisdictions"),
    )
    monkeypatch.setattr(
        seed_module,
        "SqlAlchemyAuthorityRepository",
        lambda value: Repository(value, "authorities"),
    )
    monkeypatch.setattr(
        seed_module,
        "SqlAlchemyAuthorityEndpointRepository",
        lambda value: Repository(value, "endpoints"),
    )
    monkeypatch.setattr(
        seed_module,
        "SqlAlchemySourceRepository",
        lambda value: Repository(value, "sources"),
    )
    monkeypatch.setattr(
        seed_module,
        "SqlAlchemyDocumentRepository",
        lambda value: Repository(value, "documents"),
    )

    seed_module.seed()
    first_counts = {name: len(items) for name, items in session.stores.items()}
    seed_module.seed()

    assert first_counts == {
        "jurisdictions": 1,
        "authorities": len(seed_module.INITIAL_NIGERIAN_AUTHORITIES),
        "endpoints": len(seed_module.INITIAL_NIGERIAN_AUTHORITY_ENDPOINTS),
        "sources": len(seed_module.INITIAL_NIGERIAN_REGULATORY_SOURCES),
        "documents": len(seed_module.INITIAL_NIGERIAN_DOCUMENTS),
    }
    assert {name: len(items) for name, items in session.stores.items()} == first_counts
    assert session.commits == 2
    assert all(item.status.value == "DISCOVERED" for item in session.stores["sources"].values())
    assert all(
        item.verification_status.value == "UNVERIFIED"
        for item in session.stores["endpoints"].values()
    )


def test_registry_seed_refuses_to_overwrite_conflicting_existing_record(monkeypatch):
    session = Session()
    session.stores["jurisdictions"] = {
        "ng": object(),
    }
    monkeypatch.setattr(seed_module, "SessionFactory", lambda: session)
    monkeypatch.setattr(
        seed_module,
        "SqlAlchemyJurisdictionRepository",
        lambda value: Repository(value, "jurisdictions"),
    )

    import pytest

    with pytest.raises(RuntimeError, match="differs from the controlled seed"):
        seed_module.seed()
    assert session.commits == 0
