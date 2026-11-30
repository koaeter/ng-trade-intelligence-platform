"""link evaluation traces to immutable rule-set and requirement revisions

Revision ID: 0040
Revises: 0039
"""
import sqlalchemy as sa
from alembic import op

revision = "0040"
down_revision = "0039"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Nullable for historical traces written before immutable provenance was
    # captured. New application writes populate both references.
    op.add_column(
        "applicability_evaluation_traces",
        sa.Column("rule_set_id", sa.String(64), nullable=True),
    )
    op.add_column(
        "applicability_evaluation_traces",
        sa.Column("requirement_revision_id", sa.String(64), nullable=True),
    )
    op.create_foreign_key(
        "fk_applicability_traces_rule_set",
        "applicability_evaluation_traces",
        "rule_set_versions",
        ["rule_set_id"],
        ["id"],
    )
    op.create_foreign_key(
        "fk_applicability_traces_requirement_revision",
        "applicability_evaluation_traces",
        "requirement_revisions",
        ["requirement_revision_id"],
        ["id"],
    )
    op.create_index(
        "ix_applicability_traces_rule_set_id",
        "applicability_evaluation_traces",
        ["rule_set_id"],
    )
    op.create_index(
        "ix_applicability_traces_requirement_revision_id",
        "applicability_evaluation_traces",
        ["requirement_revision_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_applicability_traces_requirement_revision_id",
        table_name="applicability_evaluation_traces",
    )
    op.drop_index(
        "ix_applicability_traces_rule_set_id",
        table_name="applicability_evaluation_traces",
    )
    op.drop_constraint(
        "fk_applicability_traces_requirement_revision",
        "applicability_evaluation_traces",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_applicability_traces_rule_set",
        "applicability_evaluation_traces",
        type_="foreignkey",
    )
    op.drop_column("applicability_evaluation_traces", "requirement_revision_id")
    op.drop_column("applicability_evaluation_traces", "rule_set_id")
