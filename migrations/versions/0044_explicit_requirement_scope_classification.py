"""persist explicit general applicability on candidate scopes and reviews

Revision ID: 0044
Revises: 0043
"""
import sqlalchemy as sa
from alembic import op

revision = "0044"
down_revision = "0043"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "requirement_scope_candidates",
        sa.Column(
            "scope_is_general",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "requirement_candidate_reviews",
        sa.Column("scope_is_general", sa.Boolean(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("requirement_candidate_reviews", "scope_is_general")
    op.drop_column("requirement_scope_candidates", "scope_is_general")
