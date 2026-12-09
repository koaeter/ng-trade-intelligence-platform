"""record explicit review of structured candidate conditions

Revision ID: 0045
Revises: 0044
"""
import sqlalchemy as sa
from alembic import op

revision = "0045"
down_revision = "0044"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "requirement_candidate_reviews",
        sa.Column(
            "conditions_reviewed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    op.drop_column("requirement_candidate_reviews", "conditions_reviewed")
