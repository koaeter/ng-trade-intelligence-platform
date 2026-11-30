"""Register all SQLAlchemy models on the shared declarative metadata.

Importing this package is the single entry point for persistence-model
registration. This is important for SQLAlchemy operations that inspect the
complete metadata (including foreign keys to models defined in other modules).
"""

from infrastructure.database import (  # noqa: F401
    authority_endpoint_models,
    authority_registry_models,
    authority_scope_models,
    authority_models,
    fact_type_models,
    jurisdiction_models,
    models,
    regulatory_domain_models,
    security_audit_models,
)
