"""PostgreSQL integration coverage for immutable provision review history."""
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
        / "0041_provision_candidate_review_integrity.py"
    )
    spec = importlib.util.spec_from_file_location(
        "provision_candidate_review_migration_0041", migration_path
    )
    assert spec is not None
    assert spec.loader is not None
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    return migration


@pytest.mark.integration
def test_postgres_provision_candidate_reviews_are_validated_and_append_only():
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not configured")

    engine = create_engine(database_url)
    schema_name = f"provision_review_test_{uuid4().hex}"
    quoted_schema = f'"{schema_name}"'
    migration = _load_migration()

    try:
        with engine.connect() as connection:
            connection.execute(text(f"CREATE SCHEMA {quoted_schema}"))
            connection.commit()
            connection.execute(text(f"SET search_path TO {quoted_schema}"))
            connection.commit()
            connection.execute(
                text(
                    """
                    CREATE TABLE provision_candidates (
                        id varchar(64) PRIMARY KEY
                    )
                    """
                )
            )
            connection.execute(
                text(
                    """
                    CREATE TABLE provision_candidate_reviews (
                        id varchar(64) PRIMARY KEY,
                        candidate_id varchar(64) NOT NULL
                            REFERENCES provision_candidates(id) ON DELETE CASCADE,
                        reviewer_reference varchar(255) NOT NULL,
                        decision varchar(32) NOT NULL,
                        reason text,
                        reviewed_at timestamptz NOT NULL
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
                    INSERT INTO provision_candidate_reviews (
                        id, candidate_id, reviewer_reference, decision, reason, reviewed_at
                    ) VALUES (
                        'review-1', 'candidate-1', 'reviewer-1', 'ACCEPTED',
                        'Verified source provision', CURRENT_TIMESTAMP
                    )
                    """
                )
            )
            connection.commit()

            invalid_cases = [
                {
                    "id": "bad-decision",
                    "candidate_id": "candidate-1",
                    "reviewer_reference": "reviewer-1",
                    "decision": "EXTRACTED",
                },
                {
                    "id": "blank-reviewer",
                    "candidate_id": "candidate-1",
                    "reviewer_reference": "   ",
                    "decision": "REVIEWED",
                },
            ]
            insert_review = text(
                """
                INSERT INTO provision_candidate_reviews (
                    id, candidate_id, reviewer_reference, decision, reviewed_at
                ) VALUES (
                    :id, :candidate_id, :reviewer_reference, :decision, CURRENT_TIMESTAMP
                )
                """
            )
            for values in invalid_cases:
                with pytest.raises(DBAPIError):
                    connection.execute(insert_review, values)
                connection.rollback()

            statements = [
                (
                    "UPDATE provision_candidate_reviews SET decision = 'REJECTED' "
                    "WHERE id = 'review-1'"
                ),
                "DELETE FROM provision_candidate_reviews WHERE id = 'review-1'",
                "TRUNCATE TABLE provision_candidate_reviews",
                "DELETE FROM provision_candidates WHERE id = 'candidate-1'",
            ]
            for statement in statements:
                with pytest.raises(DBAPIError):
                    connection.execute(text(statement))
                connection.rollback()

            count = connection.scalar(
                text(
                    "SELECT count(*) FROM provision_candidate_reviews "
                    "WHERE id = 'review-1'"
                )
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
