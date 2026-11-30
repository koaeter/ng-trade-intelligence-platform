"""add append-only application security audit events

Revision ID: 0039
Revises: 0038
"""
import sqlalchemy as sa
from alembic import op

revision = "0039"
down_revision = "0038"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "security_audit_events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("method", sa.String(length=10), nullable=False),
        sa.Column("route_template", sa.String(length=255), nullable=False),
        sa.Column("outcome", sa.String(length=16), nullable=False),
        sa.Column("reason", sa.String(length=64), nullable=False),
        sa.Column("http_status", sa.Integer(), nullable=False),
        sa.Column("actor_classification", sa.String(length=32), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "event_type = 'mutation_blocked'",
            name="ck_security_audit_event_type",
        ),
        sa.CheckConstraint("method = 'POST'", name="ck_security_audit_method"),
        sa.CheckConstraint(
            "route_template IN ("
            "'/api/v1/export-scenarios',"
            "'/api/v1/export-scenarios/{scenario_id}/evaluate',"
            "'/api/v1/authority-endpoints/{endpoint_id}/verify',"
            "'/api/v1/sources',"
            "'/api/v1/documents',"
            "'/api/v1/provisions'"
            ")",
            name="ck_security_audit_route_template",
        ),
        sa.CheckConstraint("outcome = 'denied'", name="ck_security_audit_outcome"),
        sa.CheckConstraint(
            "reason = 'keycloak_verification_pending'",
            name="ck_security_audit_reason",
        ),
        sa.CheckConstraint("http_status = 503", name="ck_security_audit_http_status"),
        sa.CheckConstraint(
            "actor_classification = 'unverified'",
            name="ck_security_audit_actor_classification",
        ),
    )
    op.create_index(
        "ix_security_audit_events_occurred_at",
        "security_audit_events",
        ["occurred_at"],
    )
    op.create_index(
        "ix_security_audit_events_route_template",
        "security_audit_events",
        ["route_template"],
    )

    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            """
            CREATE FUNCTION prevent_security_audit_event_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'security_audit_events is append-only';
            END;
            $$ LANGUAGE plpgsql;
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_security_audit_events_append_only
            BEFORE UPDATE OR DELETE ON security_audit_events
            FOR EACH ROW
            EXECUTE FUNCTION prevent_security_audit_event_mutation();
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_security_audit_events_no_truncate
            BEFORE TRUNCATE ON security_audit_events
            FOR EACH STATEMENT
            EXECUTE FUNCTION prevent_security_audit_event_mutation();
            """
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "DROP TRIGGER IF EXISTS trg_security_audit_events_no_truncate "
            "ON security_audit_events"
        )
        op.execute(
            "DROP TRIGGER IF EXISTS trg_security_audit_events_append_only "
            "ON security_audit_events"
        )
        op.execute("DROP FUNCTION IF EXISTS prevent_security_audit_event_mutation()")
    op.drop_index(
        "ix_security_audit_events_route_template",
        table_name="security_audit_events",
    )
    op.drop_index(
        "ix_security_audit_events_occurred_at",
        table_name="security_audit_events",
    )
    op.drop_table("security_audit_events")
