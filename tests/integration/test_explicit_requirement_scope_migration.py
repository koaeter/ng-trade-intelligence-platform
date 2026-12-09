"""PostgreSQL integration coverage for explicit requirement scope classification."""

import importlib.util
import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text


@pytest.mark.integration
def test_postgres_explicit_scope_classification_preserves_legacy_unknown_reviews():
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not configured")

    engine = create_engine(database_url)
    schema_name = f"requirement_scope_test_{uuid4().hex}"
    quoted_schema = f'"{schema_name}"'
    migration_path = (
        Path(__file__).parents[2]
        / "migrations"
        / "versions"
        / "0044_explicit_requirement_scope_classification.py"
    )

    try:
        with engine.connect() as connection:
            connection.execute(text(f"CREATE SCHEMA {quoted_schema}"))
            connection.commit()
            connection.execute(text(f"SET search_path TO {quoted_schema}"))
            connection.commit()
            connection.execute(
                text("CREATE TABLE requirement_candidates (id varchar(64) PRIMARY KEY)")
            )
            connection.execute(
                text(
                    """
                    CREATE TABLE requirement_scope_candidates (
                        candidate_id varchar(64) PRIMARY KEY,
                        product_ids json NOT NULL,
                        hs_codes json NOT NULL,
                        origin_country_codes json NOT NULL,
                        destination_market_codes json NOT NULL,
                        effective_from date,
                        effective_to date,
                        conditions json NOT NULL
                    )
                    """
                )
            )
            connection.execute(
                text(
                    """
                    CREATE TABLE requirement_candidate_reviews (
                        id varchar(64) PRIMARY KEY,
                        candidate_id varchar(64) NOT NULL,
                        reviewer_reference varchar(255) NOT NULL,
                        scope_reviewed boolean NOT NULL,
                        reviewed_at timestamptz NOT NULL,
                        decision varchar(32)
                    )
                    """
                )
            )
            connection.execute(
                text("INSERT INTO requirement_candidates (id) VALUES ('candidate-1')")
            )
            connection.execute(
                text(
                    """
                    INSERT INTO requirement_scope_candidates (
                        candidate_id, product_ids, hs_codes, origin_country_codes,
                        destination_market_codes, conditions
                    ) VALUES (
                        'candidate-1', '[]', '[]', '[]', '[]', '[]'
                    )
                    """
                )
            )
            connection.execute(
                text(
                    """
                    INSERT INTO requirement_candidate_reviews (
                        id, candidate_id, reviewer_reference, scope_reviewed,
                        reviewed_at, decision
                    ) VALUES (
                        'legacy-review', 'candidate-1', 'legacy-reviewer',
                        false, CURRENT_TIMESTAMP, NULL
                    )
                    """
                )
            )
            connection.commit()

            spec = importlib.util.spec_from_file_location(
                "explicit_requirement_scope_migration_0044", migration_path
            )
            assert spec is not None
            assert spec.loader is not None
            migration = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(migration)
            with Operations.context(MigrationContext.configure(connection)):
                migration.upgrade()
            connection.commit()

            legacy_scope = connection.execute(
                text(
                    "SELECT scope_is_general FROM requirement_scope_candidates "
                    "WHERE candidate_id = 'candidate-1'"
                )
            ).scalar_one()
            assert legacy_scope is False

            legacy_review = connection.execute(
                text(
                    "SELECT scope_is_general FROM requirement_candidate_reviews "
                    "WHERE id = 'legacy-review'"
                )
            ).scalar_one()
            assert legacy_review is None

            connection.execute(
                text(
                    """
                    INSERT INTO requirement_candidate_reviews (
                        id, candidate_id, reviewer_reference, scope_reviewed,
                        reviewed_at, decision, scope_is_general
                    ) VALUES (
                        'new-review', 'candidate-1', 'reviewer-1', true,
                        CURRENT_TIMESTAMP, 'REVIEWED', true
                    )
                    """
                )
            )
            connection.commit()
            recorded = connection.execute(
                text(
                    "SELECT scope_is_general FROM requirement_candidate_reviews "
                    "WHERE id = 'new-review'"
                )
            ).scalar_one()
            assert recorded is True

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
