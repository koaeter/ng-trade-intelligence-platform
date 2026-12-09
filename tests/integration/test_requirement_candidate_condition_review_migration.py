"""PostgreSQL migration coverage for explicit condition-review provenance."""

import importlib.util
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text


@pytest.mark.integration
def test_postgres_condition_review_migration_preserves_legacy_reviews():
    import os

    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not configured")

    engine = create_engine(database_url)
    schema_name = f"condition_review_test_{uuid4().hex}"
    quoted_schema = f'"{schema_name}"'
    migration_path = (
        Path(__file__).parents[2]
        / "migrations"
        / "versions"
        / "0045_requirement_candidate_condition_review.py"
    )

    try:
        with engine.connect() as connection:
            connection.execute(text(f"CREATE SCHEMA {quoted_schema}"))
            connection.commit()
            connection.execute(text(f"SET search_path TO {quoted_schema}"))
            connection.commit()
            connection.execute(
                text(
                    """
                    CREATE TABLE requirement_candidate_reviews (
                        id varchar(64) PRIMARY KEY,
                        candidate_id varchar(64) NOT NULL,
                        reviewer_reference varchar(255) NOT NULL,
                        scope_reviewed boolean NOT NULL,
                        reviewed_at timestamptz NOT NULL,
                        decision varchar(32),
                        scope_is_general boolean
                    )
                    """
                )
            )
            connection.execute(
                text(
                    """
                    INSERT INTO requirement_candidate_reviews (
                        id, candidate_id, reviewer_reference, scope_reviewed,
                        reviewed_at, decision, scope_is_general
                    ) VALUES (
                        'legacy-review', 'candidate-1', 'legacy-reviewer',
                        false, CURRENT_TIMESTAMP, NULL, NULL
                    )
                    """
                )
            )
            connection.commit()

            spec = importlib.util.spec_from_file_location(
                "requirement_candidate_condition_review_migration_0045",
                migration_path,
            )
            assert spec is not None and spec.loader is not None
            migration = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(migration)
            with Operations.context(MigrationContext.configure(connection)):
                migration.upgrade()
            connection.commit()

            legacy = connection.execute(
                text(
                    "SELECT conditions_reviewed FROM requirement_candidate_reviews "
                    "WHERE id = 'legacy-review'"
                )
            ).scalar_one()
            assert legacy is False

            connection.execute(
                text(
                    """
                    INSERT INTO requirement_candidate_reviews (
                        id, candidate_id, reviewer_reference, scope_reviewed,
                        reviewed_at, decision, scope_is_general, conditions_reviewed
                    ) VALUES (
                        'new-review', 'candidate-1', 'reviewer-1',
                        true, CURRENT_TIMESTAMP, 'REVIEWED', true, true
                    )
                    """
                )
            )
            connection.commit()
            assert connection.execute(
                text(
                    "SELECT conditions_reviewed FROM requirement_candidate_reviews "
                    "WHERE id = 'new-review'"
                )
            ).scalar_one() is True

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
