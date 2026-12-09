"""link accepted provisions to their originating provision candidate

Revision ID: 0042
Revises: 0041
"""
import sqlalchemy as sa
from alembic import op

revision = "0042"
down_revision = "0041"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "provisions",
        sa.Column("candidate_id", sa.String(64), nullable=True),
    )
    op.create_foreign_key(
        "fk_provisions_candidate_id",
        "provisions",
        "provision_candidates",
        ["candidate_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_unique_constraint(
        "uq_provisions_candidate_id",
        "provisions",
        ["candidate_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_provisions_candidate_id",
        "provisions",
        type_="unique",
    )
    op.drop_constraint(
        "fk_provisions_candidate_id",
        "provisions",
        type_="foreignkey",
    )
    op.drop_column("provisions", "candidate_id")
