"""persist exact segment-relative spans for provision candidates

Revision ID: 0046
Revises: 0045
"""

import sqlalchemy as sa
from alembic import op

revision = "0046"
down_revision = "0045"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "provision_candidates",
        sa.Column("source_start", sa.Integer(), nullable=True),
    )
    op.add_column(
        "provision_candidates",
        sa.Column("source_end", sa.Integer(), nullable=True),
    )
    op.create_check_constraint(
        "ck_provision_candidate_source_span",
        "provision_candidates",
        "(source_start IS NULL AND source_end IS NULL) OR "
        "(source_start IS NOT NULL AND source_end IS NOT NULL "
        "AND source_start >= 0 AND source_end > source_start)",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_provision_candidate_source_span",
        "provision_candidates",
        type_="check",
    )
    op.drop_column("provision_candidates", "source_end")
    op.drop_column("provision_candidates", "source_start")
