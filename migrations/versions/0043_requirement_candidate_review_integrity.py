"""preserve decisions and immutability for requirement candidate reviews

Revision ID: 0043
Revises: 0042
"""
import sqlalchemy as sa
from alembic import op

revision = "0043"
down_revision = "0042"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "requirement_candidate_reviews",
        sa.Column("decision", sa.String(32), nullable=True),
    )
    op.create_check_constraint(
        "ck_requirement_candidate_review_decision",
        "requirement_candidate_reviews",
        "decision IS NULL OR decision IN ('REVIEWED', 'REJECTED')",
    )

    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            """
            CREATE FUNCTION prevent_requirement_candidate_review_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'requirement_candidate_reviews is append-only';
            END;
            $$ LANGUAGE plpgsql;
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_requirement_candidate_reviews_append_only
            BEFORE UPDATE OR DELETE ON requirement_candidate_reviews
            FOR EACH ROW
            EXECUTE FUNCTION prevent_requirement_candidate_review_mutation();
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_requirement_candidate_reviews_no_truncate
            BEFORE TRUNCATE ON requirement_candidate_reviews
            FOR EACH STATEMENT
            EXECUTE FUNCTION prevent_requirement_candidate_review_mutation();
            """
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "DROP TRIGGER IF EXISTS trg_requirement_candidate_reviews_no_truncate "
            "ON requirement_candidate_reviews"
        )
        op.execute(
            "DROP TRIGGER IF EXISTS trg_requirement_candidate_reviews_append_only "
            "ON requirement_candidate_reviews"
        )
        op.execute(
            "DROP FUNCTION IF EXISTS prevent_requirement_candidate_review_mutation()"
        )
    op.drop_constraint(
        "ck_requirement_candidate_review_decision",
        "requirement_candidate_reviews",
        type_="check",
    )
    op.drop_column("requirement_candidate_reviews", "decision")
