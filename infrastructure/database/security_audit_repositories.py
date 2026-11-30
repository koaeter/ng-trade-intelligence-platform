"""Persistence operations for append-only application security events."""
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from infrastructure.database.security_audit_models import (
    LOCKED_MUTATION_ROUTE_TEMPLATES,
    SecurityAuditEventModel,
)


class SqlAlchemySecurityAuditRepository:
    """Create and read security audit events; intentionally exposes no mutation API."""

    ALLOWED_EVENT_TYPES = frozenset({"mutation_blocked"})
    ALLOWED_METHODS = frozenset({"POST"})
    ALLOWED_ROUTES = frozenset(LOCKED_MUTATION_ROUTE_TEMPLATES)
    ALLOWED_OUTCOMES = frozenset({"denied"})
    ALLOWED_REASONS = frozenset({"keycloak_verification_pending"})
    ALLOWED_STATUSES = frozenset({503})
    ALLOWED_ACTORS = frozenset({"unverified"})

    def __init__(self, session: Session) -> None:
        self._session = session

    def record(
        self,
        *,
        event_id: str | None = None,
        event_type: str,
        method: str,
        route_template: str,
        outcome: str,
        reason: str,
        http_status: int,
        actor_classification: str,
        occurred_at: datetime,
    ) -> str:
        if event_type not in self.ALLOWED_EVENT_TYPES:
            raise ValueError("Unsupported security audit event type")
        if method not in self.ALLOWED_METHODS:
            raise ValueError("Unsupported security audit method")
        if route_template not in self.ALLOWED_ROUTES:
            raise ValueError("Unsupported security audit route")
        if outcome not in self.ALLOWED_OUTCOMES:
            raise ValueError("Unsupported security audit outcome")
        if reason not in self.ALLOWED_REASONS:
            raise ValueError("Unsupported security audit reason")
        if http_status not in self.ALLOWED_STATUSES:
            raise ValueError("Unsupported security audit HTTP status")
        if actor_classification not in self.ALLOWED_ACTORS:
            raise ValueError("Unsupported security audit actor classification")
        if occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
            raise ValueError("Security audit timestamp must be timezone-aware")

        identifier = event_id or str(uuid4())
        self._session.add(
            SecurityAuditEventModel(
                id=identifier,
                event_type=event_type,
                method=method,
                route_template=route_template,
                outcome=outcome,
                reason=reason,
                http_status=http_status,
                actor_classification=actor_classification,
                occurred_at=occurred_at.astimezone(UTC),
            )
        )
        self._session.flush()
        return identifier

    def list_recent(self, *, limit: int = 100) -> list[SecurityAuditEventModel]:
        if not 1 <= limit <= 500:
            raise ValueError("Security audit query limit must be between 1 and 500")
        return list(
            self._session.scalars(
                select(SecurityAuditEventModel)
                .order_by(
                    SecurityAuditEventModel.occurred_at.desc(),
                    SecurityAuditEventModel.id.desc(),
                )
                .limit(limit)
            ).all()
        )
