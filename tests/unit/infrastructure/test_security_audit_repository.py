from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from infrastructure.database.base import Base
from infrastructure.database.security_audit_models import SecurityAuditEventModel
from infrastructure.database.security_audit_repositories import (
    SqlAlchemySecurityAuditRepository,
)
from infrastructure.database.security_audit_writer import (
    record_security_audit_event,
)


def _event_values(*, occurred_at: datetime | None = None) -> dict:
    return {
        "event_type": "mutation_blocked",
        "method": "POST",
        "route_template": "/api/v1/sources",
        "outcome": "denied",
        "reason": "keycloak_verification_pending",
        "http_status": 503,
        "actor_classification": "unverified",
        "occurred_at": occurred_at or datetime(2026, 11, 30, 8, 0, tzinfo=UTC),
    }


def _database():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    return engine, sessionmaker(bind=engine, expire_on_commit=False)


def test_security_audit_writer_commits_in_an_independent_transaction():
    engine, factory = _database()
    try:
        event_id = record_security_audit_event(
            factory,
            event_id=str(uuid4()),
            **_event_values(),
        )

        with factory() as session:
            event = session.get(SecurityAuditEventModel, event_id)
            assert event is not None
            assert event.event_type == "mutation_blocked"
            assert event.method == "POST"
            assert event.route_template == "/api/v1/sources"
            assert event.outcome == "denied"
            assert event.reason == "keycloak_verification_pending"
            assert event.http_status == 503
            assert event.actor_classification == "unverified"
            assert event.occurred_at == datetime(2026, 11, 30, 8, 0)
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_security_audit_repository_returns_newest_events_first():
    engine, factory = _database()
    try:
        with factory() as session:
            repository = SqlAlchemySecurityAuditRepository(session)
            older_id = repository.record(
                event_id="older-event",
                **_event_values(occurred_at=datetime(2026, 11, 30, 7, 0, tzinfo=UTC)),
            )
            newer_id = repository.record(
                event_id="newer-event",
                **_event_values(occurred_at=datetime(2026, 11, 30, 8, 0, tzinfo=UTC)),
            )
            session.commit()

        with factory() as session:
            events = SqlAlchemySecurityAuditRepository(session).list_recent(limit=1)
            assert [event.id for event in events] == [newer_id]
            assert older_id != newer_id
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("event_type", "unknown", "event type"),
        ("method", "PUT", "method"),
        ("route_template", "/api/v1/sources/secret-id", "route"),
        ("outcome", "succeeded", "outcome"),
        ("reason", "other", "reason"),
        ("http_status", 200, "HTTP status"),
        ("actor_classification", "admin", "actor classification"),
        ("occurred_at", datetime(2026, 11, 30, 8, 0), "timezone-aware"),
    ],
)
def test_security_audit_repository_rejects_values_outside_fixed_contract(
    field, value, message
):
    engine, factory = _database()
    try:
        with factory() as session:
            values = _event_values()
            values[field] = value
            with pytest.raises(ValueError, match=message):
                SqlAlchemySecurityAuditRepository(session).record(**values)
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.mark.parametrize("limit", [0, -1, 501])
def test_security_audit_query_limit_is_bounded(limit):
    engine, factory = _database()
    try:
        with factory() as session:
            with pytest.raises(ValueError, match="between 1 and 500"):
                SqlAlchemySecurityAuditRepository(session).list_recent(limit=limit)
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_database_constraints_reject_non_blocked_security_event():
    engine, factory = _database()
    try:
        with factory() as session:
            values = _event_values()
            values["outcome"] = "succeeded"
            session.add(SecurityAuditEventModel(id="invalid-event", **values))
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
