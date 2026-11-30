"""PostgreSQL integration coverage for the security audit append-only migration."""
import importlib.util
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import sessionmaker

from infrastructure.database.base import Base
from infrastructure.database.models import ProductModel
from infrastructure.database.security_audit_models import SecurityAuditEventModel
from infrastructure.database.security_audit_writer import record_security_audit_event


def _load_migration():
    migration_path = (
        Path(__file__).parents[2]
        / "migrations"
        / "versions"
        / "0039_security_audit_events.py"
    )
    spec = importlib.util.spec_from_file_location(
        "security_audit_migration_0039", migration_path
    )
    assert spec is not None
    assert spec.loader is not None
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    return migration


@pytest.mark.integration
def test_postgres_security_audit_migration_rejects_update_delete_and_truncate():
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not configured")

    engine = create_engine(database_url)
    schema_name = f"security_audit_test_{uuid4().hex}"
    quoted_schema = f'"{schema_name}"'
    migration = _load_migration()

    try:
        with engine.connect() as connection:
            connection.execute(text(f"CREATE SCHEMA {quoted_schema}"))
            connection.commit()
            connection.execute(text(f"SET search_path TO {quoted_schema}"))
            connection.commit()

            with Operations.context(MigrationContext.configure(connection)):
                migration.upgrade()
            connection.commit()

            connection.execute(
                text(
                    """
                    INSERT INTO security_audit_events (
                        id, event_type, method, route_template, outcome,
                        reason, http_status, actor_classification, occurred_at
                    ) VALUES (
                        'event-1', 'mutation_blocked', 'POST', '/api/v1/sources',
                        'denied', 'keycloak_verification_pending', 503, 'unverified',
                        CURRENT_TIMESTAMP
                    )
                    """
                )
            )
            connection.commit()

            invalid_event = {
                "event_type": "mutation_blocked",
                "method": "POST",
                "route_template": "/api/v1/sources",
                "outcome": "denied",
                "reason": "keycloak_verification_pending",
                "http_status": 503,
                "actor_classification": "unverified",
            }
            invalid_event_cases = [
                ("bad-event-type", {"event_type": "unknown"}),
                ("bad-method", {"method": "PUT"}),
                ("bad-route", {"route_template": "/api/v1/sources/caller-value"}),
                ("bad-outcome", {"outcome": "allowed"}),
                ("bad-reason", {"reason": "other"}),
                ("bad-status", {"http_status": 200}),
                ("bad-actor", {"actor_classification": "identified"}),
            ]
            insert_invalid = text(
                """
                INSERT INTO security_audit_events (
                    id, event_type, method, route_template, outcome, reason,
                    http_status, actor_classification, occurred_at
                ) VALUES (
                    :id, :event_type, :method, :route_template, :outcome, :reason,
                    :http_status, :actor_classification, CURRENT_TIMESTAMP
                )
                """
            )
            for event_id, overrides in invalid_event_cases:
                values = {**invalid_event, **overrides, "id": event_id}
                with pytest.raises(DBAPIError):
                    connection.execute(insert_invalid, values)
                connection.rollback()

            for statement in (
                "UPDATE security_audit_events SET outcome = 'allowed' WHERE id = 'event-1'",
                "DELETE FROM security_audit_events WHERE id = 'event-1'",
                "TRUNCATE TABLE security_audit_events",
            ):
                with pytest.raises(DBAPIError):
                    connection.execute(text(statement))
                connection.rollback()

            count = connection.scalar(
                text("SELECT count(*) FROM security_audit_events WHERE id = 'event-1'")
            )
            assert count == 1

            with Operations.context(MigrationContext.configure(connection)):
                migration.downgrade()
            connection.commit()
            connection.execute(text("SET search_path TO public"))
            connection.commit()
            connection.execute(text(f"DROP SCHEMA {quoted_schema} CASCADE"))
            connection.commit()
    finally:
        with engine.begin() as connection:
            connection.execute(text(f"DROP SCHEMA IF EXISTS {quoted_schema} CASCADE"))
        engine.dispose()



@pytest.mark.integration
def test_security_audit_commit_survives_unrelated_transaction_rollback():
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not configured")

    engine = create_engine(database_url, pool_size=5)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    product_id = f"uncommitted-{uuid4()}"
    event_id = str(uuid4())
    business_session = factory()

    try:
        business_session.add(
            ProductModel(id=product_id, name="Uncommitted test product")
        )
        business_session.flush()

        record_security_audit_event(
            factory,
            event_id=event_id,
            event_type="mutation_blocked",
            method="POST",
            route_template="/api/v1/sources",
            outcome="denied",
            reason="keycloak_verification_pending",
            http_status=503,
            actor_classification="unverified",
            occurred_at=datetime.now(UTC),
        )

        business_session.rollback()
        with factory() as audit_session:
            assert audit_session.get(SecurityAuditEventModel, event_id) is not None
            assert audit_session.get(ProductModel, product_id) is None
    finally:
        business_session.close()
        engine.dispose()
