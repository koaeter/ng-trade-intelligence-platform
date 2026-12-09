"""PostgreSQL integration coverage for immutable requirement review history."""

import os
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError


@pytest.mark.integration
def test_postgres_requirement_candidate_reviews_record_decisions_and_are_append_only():
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not configured")

    engine = create_engine(database_url)
    schema_name = f"requirement_review_test_{uuid4().hex}"
    quoted_schema = f'"{schema_name}"'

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
                    CREATE TABLE requirement_candidate_reviews (
                        id varchar(64) PRIMARY KEY,
                        candidate_id varchar(64) NOT NULL
                            REFERENCES requirement_candidates(id) ON DELETE CASCADE,
                        reviewer_reference varchar(255) NOT NULL,
                        scope_reviewed boolean NOT NULL,
                        reviewed_at timestamptz NOT NULL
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
                    INSERT INTO requirement_candidate_reviews (
                        id, candidate_id, reviewer_reference, scope_reviewed, reviewed_at
                    ) VALUES (
                        'legacy-review', 'candidate-1', 'legacy-reviewer',
                        false, CURRENT_TIMESTAMP
                    )
                    """
                )
            )
            connection.commit()

            migration_path = (
                __import__("pathlib").Path(__file__).parents[2]
                / "migrations"
                / "versions"
                / "0043_requirement_candidate_review_integrity.py"
            )
            import importlib.util

            spec = importlib.util.spec_from_file_location(
                "requirement_candidate_review_migration_0043", migration_path
            )
            assert spec is not None
            assert spec.loader is not None
            migration = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(migration)

            with Operations.context(MigrationContext.configure(connection)):
                migration.upgrade()
            connection.commit()

            legacy = connection.execute(
                text(
                    "SELECT decision FROM requirement_candidate_reviews "
                    "WHERE id = 'legacy-review'"
                )
            ).one()
            assert legacy[0] is None

            connection.execute(
                text(
                    """
                    INSERT INTO requirement_candidate_reviews (
                        id, candidate_id, reviewer_reference, scope_reviewed,
                        reviewed_at, decision
                    ) VALUES (
                        'new-review', 'candidate-1', 'reviewer-1', true,
                        CURRENT_TIMESTAMP, 'REVIEWED'
                    )
                    """
                )
            )
            connection.commit()

            with pytest.raises(DBAPIError):
                connection.execute(
                    text(
                        """
                        INSERT INTO requirement_candidate_reviews (
                            id, candidate_id, reviewer_reference, scope_reviewed,
                            reviewed_at, decision
                        ) VALUES (
                            'bad-review', 'candidate-1', 'reviewer-1', true,
                            CURRENT_TIMESTAMP, 'ACCEPTED'
                        )
                        """
                    )
                )
            connection.rollback()

            for statement in (
                "UPDATE requirement_candidate_reviews SET scope_reviewed = false "
                "WHERE id = 'new-review'",
                "DELETE FROM requirement_candidate_reviews WHERE id = 'new-review'",
                "TRUNCATE TABLE requirement_candidate_reviews",
                "DELETE FROM requirement_candidates WHERE id = 'candidate-1'",
            ):
                with pytest.raises(DBAPIError):
                    connection.execute(text(statement))
                connection.rollback()

            count = connection.scalar(
                text(
                    "SELECT count(*) FROM requirement_candidate_reviews "
                    "WHERE id IN ('legacy-review', 'new-review')"
                )
            )
            assert count == 2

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
