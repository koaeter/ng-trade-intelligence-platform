"""PostgreSQL integration coverage for the security audit append-only migration."""
import importlib.util
import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError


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
