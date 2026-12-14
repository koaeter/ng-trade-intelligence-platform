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


def downgrade() -> None:
    op.drop_column("provision_candidates", "source_end")
    op.drop_column("provision_candidates", "source_start")
