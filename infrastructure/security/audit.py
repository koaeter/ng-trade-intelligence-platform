"""Payload-free audit events for API operations blocked by the mutation lock."""
from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import Request

from infrastructure.database.security_audit_writer import (
    record_security_audit_event,
)
from infrastructure.database.session import SecurityAuditSessionFactory

security_audit_logger = logging.getLogger("ng_trade_intelligence.security.audit")


def record_blocked_mutation(request: Request) -> None:
    """Persist and log a blocked-mutation event without sensitive request data.

    Persistence uses its own committed database transaction. If the database is
    unavailable, the denial remains in force and the JSON log is retained as a
    fallback for the deployment's configured log collector.
    """
    route = request.scope.get("route")
    occurred_at = datetime.now(UTC)
    event_id = str(uuid4())
    route_template = getattr(route, "path", "<unmatched>")
    event_type = "mutation_blocked"
    method = request.method
    outcome = "denied"
    reason = "keycloak_verification_pending"
    http_status = 503
    actor_classification = "unverified"
    event = {
        "event": event_type,
        "event_id": event_id,
        "occurred_at": occurred_at.isoformat(),
        "method": method,
        "route": route_template,
        "outcome": outcome,
        "reason": reason,
        "http_status": http_status,
        "actor": actor_classification,
    }

    persisted = False
    try:
        record_security_audit_event(
            SecurityAuditSessionFactory,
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
        persisted = True
    except Exception as exc:  # The request must remain denied if the audit DB is unavailable.
        security_audit_logger.error(
            "security_audit_persistence_failed",
            extra={
                "security_audit_event_id": event_id,
                "security_audit_error_type": type(exc).__name__,
            },
        )

    security_audit_logger.warning(
        json.dumps(event, sort_keys=True, separators=(",", ":")),
        extra={
            "security_event": event,
            "security_audit_persisted": persisted,
        },
    )
