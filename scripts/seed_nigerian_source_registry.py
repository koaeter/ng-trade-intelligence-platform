"""Seed the reviewed Nigerian authority/source registry metadata.

This seeds registry records only. Endpoints remain unverified and sources remain
DISCOVERED until a separate acquisition and human-review workflow is completed.
"""

from infrastructure.database.authority_endpoint_repositories import (
    SqlAlchemyAuthorityEndpointRepository,
)
from infrastructure.database.authority_registry_repositories import (
    SqlAlchemyAuthorityRepository,
)
from infrastructure.database.jurisdiction_repositories import (
    SqlAlchemyJurisdictionRepository,
)
from infrastructure.database.repositories import (
    SqlAlchemyDocumentRepository,
    SqlAlchemySourceRepository,
)
from infrastructure.database.session import SessionFactory
from packages.application.source.authority_endpoint_seed import (
    INITIAL_NIGERIAN_AUTHORITY_ENDPOINTS,
)
from packages.application.source.authority_seed import INITIAL_NIGERIAN_AUTHORITIES
from packages.application.source.regulatory_document_seed import (
    INITIAL_NIGERIAN_DOCUMENTS,
)
from packages.application.source.regulatory_source_seed import (
    INITIAL_NIGERIAN_REGULATORY_SOURCES,
)
from packages.domain.source.jurisdiction import Jurisdiction, JurisdictionType


def _add_if_missing(repository, item) -> None:
    existing = repository.get(item.id)
    if existing is None:
        repository.add(item)
    elif existing != item:
        raise RuntimeError(
            f"Existing registry record {item.id!r} differs from the controlled seed."
        )


def seed() -> None:
    with SessionFactory() as session:
        jurisdictions = SqlAlchemyJurisdictionRepository(session)
        authorities = SqlAlchemyAuthorityRepository(session)
        endpoints = SqlAlchemyAuthorityEndpointRepository(session)
        sources = SqlAlchemySourceRepository(session)
        documents = SqlAlchemyDocumentRepository(session)

        _add_if_missing(
            jurisdictions,
            Jurisdiction("ng", "Nigeria", JurisdictionType.COUNTRY, "NG"),
        )
        for authority in INITIAL_NIGERIAN_AUTHORITIES:
            _add_if_missing(authorities, authority)
        for endpoint in INITIAL_NIGERIAN_AUTHORITY_ENDPOINTS:
            _add_if_missing(endpoints, endpoint)
        for source in INITIAL_NIGERIAN_REGULATORY_SOURCES:
            _add_if_missing(sources, source)
        for document in INITIAL_NIGERIAN_DOCUMENTS:
            _add_if_missing(documents, document)

        session.commit()


if __name__ == "__main__":
    seed()
