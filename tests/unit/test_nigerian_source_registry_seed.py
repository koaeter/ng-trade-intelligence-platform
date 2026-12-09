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

def test_food_export_permit_guideline_is_registered_separately_and_unverified():
    from packages.application.source.authority_endpoint_seed import (
        INITIAL_NIGERIAN_AUTHORITY_ENDPOINTS,
    )
    from packages.application.source.regulatory_document_seed import (
        INITIAL_NIGERIAN_DOCUMENTS,
    )
    from packages.application.source.regulatory_source_seed import (
        INITIAL_NIGERIAN_REGULATORY_SOURCES,
    )

    source = next(
        item for item in INITIAL_NIGERIAN_REGULATORY_SOURCES
        if item.id == "nafdac-food-export-permit-guideline"
    )
    endpoint = next(
        item for item in INITIAL_NIGERIAN_AUTHORITY_ENDPOINTS
        if item.id == "nafdac-food-export-permit-guideline"
    )
    document = next(
        item for item in INITIAL_NIGERIAN_DOCUMENTS
        if item.id == "doc-nafdac-food-export-permit-guideline"
    )

    assert source.endpoint_id == endpoint.id
    assert source.official_url == endpoint.url
    assert source.status.value == "DISCOVERED"
    assert endpoint.verification_status.value == "UNVERIFIED"
    assert document.source_id == source.id
    assert document.version_label == "UNSPECIFIED"
    assert source.id != "nafdac-food-export-health-certificate"
    assert document.id != "doc-nafdac-food-health-certificate"
