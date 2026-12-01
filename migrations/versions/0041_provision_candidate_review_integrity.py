"""constrain and protect provision candidate review history

Revision ID: 0041
Revises: 0040
"""
from alembic import op
import sqlalchemy as sa

revision = "0041"
down_revision = "0040"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_provision_candidate_review_decision",
        "provision_candidate_reviews",
        "decision IN ('REVIEWED', 'ACCEPTED', 'REJECTED')",
    )
    op.create_check_constraint(
        "ck_provision_candidate_review_reviewer",
        "provision_candidate_reviews",
        "length(trim(reviewer_reference)) > 0",
    )

    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            """
            CREATE FUNCTION prevent_provision_candidate_review_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'provision_candidate_reviews is append-only';
            END;
            $$ LANGUAGE plpgsql;
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_provision_candidate_reviews_append_only
            BEFORE UPDATE OR DELETE ON provision_candidate_reviews
            FOR EACH ROW
            EXECUTE FUNCTION prevent_provision_candidate_review_mutation();
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_provision_candidate_reviews_no_truncate
            BEFORE TRUNCATE ON provision_candidate_reviews
            FOR EACH STATEMENT
            EXECUTE FUNCTION prevent_provision_candidate_review_mutation();
            """
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "DROP TRIGGER IF EXISTS trg_provision_candidate_reviews_no_truncate "
            "ON provision_candidate_reviews"
        )
        op.execute(
            "DROP TRIGGER IF EXISTS trg_provision_candidate_reviews_append_only "
            "ON provision_candidate_reviews"
        )
        op.execute(
            "DROP FUNCTION IF EXISTS prevent_provision_candidate_review_mutation()"
        )
    op.drop_constraint(
        "ck_provision_candidate_review_reviewer",
        "provision_candidate_reviews",
        type_="check",
    )
    op.drop_constraint(
        "ck_provision_candidate_review_decision",
        "provision_candidate_reviews",
        type_="check",
    )
