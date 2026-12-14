"""allow multiple provision candidates within one extraction segment

Revision ID: 0047
Revises: 0046
"""

import sqlalchemy as sa
from alembic import op

revision = "0047"
down_revision = "0046"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint(
        "uq_provision_candidates_document_segment",
        "provision_candidates",
        type_="unique",
    )
    op.create_unique_constraint(
        "uq_provision_candidates_document_segment_span",
        "provision_candidates",
        ["document_id", "extraction_segment_id", "source_start", "source_end"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_provision_candidates_document_segment_span",
        "provision_candidates",
        type_="unique",
    )
    # This downgrade is intentionally guarded by PostgreSQL uniqueness: it will
    # fail rather than discard data if multiple spans exist in one segment.
    op.create_unique_constraint(
        "uq_provision_candidates_document_segment",
        "provision_candidates",
        ["document_id", "extraction_segment_id"],
    )
