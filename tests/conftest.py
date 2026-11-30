"""Register persistence models and provide isolated security-audit storage fixtures."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from infrastructure.database import (
    authority_endpoint_models,
    authority_models,
    authority_registry_models,
    authority_scope_models,
    fact_type_models,
    jurisdiction_models,
    models,
    regulatory_domain_models,
    security_audit_models,
)
from infrastructure.database.base import Base
from infrastructure.security import audit as security_audit


@pytest.fixture
def security_audit_database(monkeypatch):
    """Provide isolated audit persistence for API tests that exercise locked writes."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(security_audit, "SecurityAuditSessionFactory", factory)
    try:
        yield factory
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


# Keep explicit imports visible to linters and document metadata registration.
__all__ = [
    "authority_endpoint_models",
    "authority_models",
    "authority_registry_models",
    "authority_scope_models",
    "fact_type_models",
    "jurisdiction_models",
    "models",
    "regulatory_domain_models",
    "security_audit_models",
]
