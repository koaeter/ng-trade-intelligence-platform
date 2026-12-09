"""PostgreSQL integration coverage for provision-to-candidate provenance."""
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
        / "0042_provision_candidate_provenance.py"
    )
    spec = importlib.util.spec_from_file_location(
        "provision_candidate_provenance_migration_0042", migration_path
    )
    assert spec is not None
    assert spec.loader is not None
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    return migration


@pytest.mark.integration
def test_postgres_provisions_retain_unique_candidate_provenance():
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not configured")

    engine = create_engine(database_url)
    schema_name = f"provision_provenance_test_{uuid4().hex}"
    quoted_schema = f'"{schema_name}"'
    migration = _load_migration()

    try:
        with engine.connect() as connection:
            connection.execute(text(f"CREATE SCHEMA {quoted_schema}"))
            connection.commit()
            connection.execute(text(f"SET search_path TO {quoted_schema}"))
            connection.commit()
            connection.execute(
                text("CREATE TABLE provision_candidates (id varchar(64) PRIMARY KEY)")
            )
            connection.execute(
                text(
                    """
                    CREATE TABLE provisions (
                        id varchar(64) PRIMARY KEY,
                        document_id varchar(64) NOT NULL,
                        locator varchar(500) NOT NULL,
                        text text NOT NULL,
                        provision_type varchar(64) NOT NULL
                    )
                    """
                )
            )
            connection.commit()

            with Operations.context(MigrationContext.configure(connection)):
                migration.upgrade()
            connection.commit()

            connection.execute(
                text("INSERT INTO provision_candidates (id) VALUES ('candidate-1')")
            )
            connection.execute(
                text(
                    """
                    INSERT INTO provisions (
                        id, document_id, locator, text, provision_type, candidate_id
                    ) VALUES (
                        'provision-1', 'document-1', 'page=4',
                        'Certificate required.', 'DOCUMENT_REQUIREMENT', 'candidate-1'
                    )
                    """
                )
            )
            connection.execute(
                text(
                    """
                    INSERT INTO provisions (
                        id, document_id, locator, text, provision_type
                    ) VALUES (
                        'legacy-provision', 'document-1', 'page=2',
                        'Legacy provision.', 'OTHER'
                    )
                    """
                )
            )
            connection.commit()

            with pytest.raises(DBAPIError):
                connection.execute(
                    text(
                        """
                        INSERT INTO provisions (
                            id, document_id, locator, text, provision_type, candidate_id
                        ) VALUES (
                            'duplicate-provision', 'document-1', 'page=5',
                            'Duplicate.', 'OTHER', 'candidate-1'
                        )
                        """
                    )
                )
            connection.rollback()

            with pytest.raises(DBAPIError):
                connection.execute(
                    text(
                        """
                        INSERT INTO provisions (
                            id, document_id, locator, text, provision_type, candidate_id
                        ) VALUES (
                            'orphan-provision', 'document-1', 'page=6',
                            'Orphan.', 'OTHER', 'missing-candidate'
                        )
                        """
                    )
                )
            connection.rollback()

            with pytest.raises(DBAPIError):
                connection.execute(
                    text("DELETE FROM provision_candidates WHERE id = 'candidate-1'")
                )
            connection.rollback()

            row = connection.execute(
                text("SELECT candidate_id FROM provisions WHERE id = 'provision-1'")
            ).one()
            assert row[0] == "candidate-1"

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
