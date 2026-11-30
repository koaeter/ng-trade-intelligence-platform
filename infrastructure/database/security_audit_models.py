"""Persistence model for payload-free application security events."""
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database.base import Base


LOCKED_MUTATION_ROUTE_TEMPLATES = (
    "/api/v1/export-scenarios",
    "/api/v1/export-scenarios/{scenario_id}/evaluate",
    "/api/v1/authority-endpoints/{endpoint_id}/verify",
    "/api/v1/sources",
    "/api/v1/documents",
    "/api/v1/provisions",
)


class SecurityAuditEventModel(Base):
    """Append-only record of a blocked legacy mutation request."""

    __tablename__ = "security_audit_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    method: Mapped[str] = mapped_column(String(10), nullable=False)
    route_template: Mapped[str] = mapped_column(String(255), nullable=False)
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)
    reason: Mapped[str] = mapped_column(String(64), nullable=False)
    http_status: Mapped[int] = mapped_column(Integer, nullable=False)
    actor_classification: Mapped[str] = mapped_column(String(32), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "event_type = 'mutation_blocked'",
            name="ck_security_audit_event_type",
        ),
        CheckConstraint("method = 'POST'", name="ck_security_audit_method"),
        CheckConstraint(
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
        CheckConstraint("outcome = 'denied'", name="ck_security_audit_outcome"),
        CheckConstraint(
            "reason = 'keycloak_verification_pending'",
            name="ck_security_audit_reason",
        ),
        CheckConstraint("http_status = 503", name="ck_security_audit_http_status"),
        CheckConstraint(
            "actor_classification = 'unverified'",
            name="ck_security_audit_actor_classification",
        ),
        Index("ix_security_audit_events_occurred_at", "occurred_at"),
        Index("ix_security_audit_events_route_template", "route_template"),
    )
