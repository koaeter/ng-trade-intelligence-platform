"""Independent-transaction writer for security audit events."""
from collections.abc import Callable
from datetime import datetime

from sqlalchemy.orm import Session

from infrastructure.database.security_audit_repositories import (
    SqlAlchemySecurityAuditRepository,
)


def record_security_audit_event(
    session_factory: Callable[[], Session],
    *,
    event_id: str,
    event_type: str,
    method: str,
    route_template: str,
    outcome: str,
    reason: str,
    http_status: int,
    actor_classification: str,
    occurred_at: datetime,
) -> str:
    """Persist one event and commit independently of the business transaction.

    Persistence errors are deliberately propagated to the caller so it can
    emit a fallback structured log without allowing the blocked request through.
    """
    with session_factory() as session:
        event_identifier = SqlAlchemySecurityAuditRepository(session).record(
            event_id=event_id,
            event_type=event_type,
            method=method,
            route_template=route_template,
            outcome=outcome,
            reason=reason,
            http_status=http_status,
            actor_classification=actor_classification,
            occurred_at=occurred_at,
        )
        session.commit()
        return event_identifier
