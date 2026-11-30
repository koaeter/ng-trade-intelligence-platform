"""Inventory and fail-closed behavior for legacy API mutation routes.

The routes remain registered for compatibility but reject writes until live
Keycloak authentication and authorization have been verified.
"""
import json
import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from apps.api.main import (
    LOCKED_MUTATION_ROUTE_KEYS,
    MUTATIONS_DISABLED_DETAIL,
    app,
)
from infrastructure.database.base import Base
from infrastructure.database.security_audit_repositories import (
    SqlAlchemySecurityAuditRepository,
)
from infrastructure.security import audit as security_audit


EXPECTED_MUTATION_ROUTES = {
    ("POST", "/api/v1/export-scenarios"),
    ("POST", "/api/v1/export-scenarios/{scenario_id}/evaluate"),
    ("POST", "/api/v1/authority-endpoints/{endpoint_id}/verify"),
    ("POST", "/api/v1/sources"),
    ("POST", "/api/v1/documents"),
    ("POST", "/api/v1/provisions"),
}


@pytest.fixture
def security_audit_database(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(security_audit, "SessionFactory", factory)
    try:
        yield factory
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_api_mutation_route_inventory_is_explicit_and_reviewed():
    write_methods = {"POST", "PUT", "PATCH", "DELETE"}
    actual = {
        (method, route.path)
        for route in app.routes
        for method in (getattr(route, "methods", set()) & write_methods)
    }

    assert actual == EXPECTED_MUTATION_ROUTES
    assert LOCKED_MUTATION_ROUTE_KEYS == EXPECTED_MUTATION_ROUTES


def test_all_legacy_mutation_routes_fail_closed_with_503(
    caplog, security_audit_database
):
    client = TestClient(app)
    requests = [
        ("POST", "/api/v1/export-scenarios", {
            "product_id": "product",
            "hs_version_id": "hs-v1",
            "hs_code": "010121",
            "origin_country_code": "NG",
            "destination_market_code": "EU",
            "scenario_date": "2026-11-26",
        }),
        ("POST", "/api/v1/export-scenarios/scenario/evaluate", None),
        ("POST", "/api/v1/authority-endpoints/endpoint/verify", None),
        ("POST", "/api/v1/sources", {
            "name": "Test source",
            "organization": "Test authority",
            "source_type": "government",
            "jurisdiction": "NG",
            "endpoint_id": "endpoint",
        }),
        ("POST", "/api/v1/documents", {
            "source_id": "source",
            "title": "Test document",
            "document_type": "regulation",
        }),
        ("POST", "/api/v1/provisions", {
            "document_id": "document",
            "locator": "section 1",
            "text": "Test provision",
            "provision_type": "requirement",
        }),
    ]

    with caplog.at_level(
        logging.WARNING, logger="ng_trade_intelligence.security.audit"
    ):
        for method, path, payload in requests:
            response = client.request(
                method,
                path,
                json=payload,
                params={"access_token": "query-secret"},
                headers={"Authorization": "Bearer header-secret"},
            )
            assert response.status_code == 503, (path, response.text)
            assert response.json()["detail"] == MUTATIONS_DISABLED_DETAIL

    audit_records = [
        record
        for record in caplog.records
        if record.name == "ng_trade_intelligence.security.audit"
        and record.levelno == logging.WARNING
    ]
    assert len(audit_records) == len(requests)
    parsed_events = [json.loads(record.getMessage()) for record in audit_records]
    assert {event["event"] for event in parsed_events} == {"mutation_blocked"}
    assert all(event["actor"] == "unverified" for event in parsed_events)
    expected_audit_fields = {
        "event",
        "event_id",
        "occurred_at",
        "method",
        "route",
        "outcome",
        "reason",
        "http_status",
        "actor",
    }
    assert all(set(event) == expected_audit_fields for event in parsed_events)
    assert {record.security_event["route"] for record in audit_records} == {
        route_path for _, route_path in EXPECTED_MUTATION_ROUTES
    }
    assert all(record.security_event["http_status"] == 503 for record in audit_records)
    assert all(record.security_event["outcome"] == "denied" for record in audit_records)
    assert all(record.security_audit_persisted is True for record in audit_records)
    audit_output = " ".join(record.getMessage() for record in audit_records)
    assert "Test provision" not in audit_output
    assert "query-secret" not in audit_output
    assert "header-secret" not in audit_output

    with security_audit_database() as session:
        persisted_events = SqlAlchemySecurityAuditRepository(session).list_recent(limit=100)
        assert len(persisted_events) == len(requests)
        assert {event.route_template for event in persisted_events} == {
            route_path for _, route_path in EXPECTED_MUTATION_ROUTES
        }
        assert all(event.http_status == 503 for event in persisted_events)

    assert client.get("/health").status_code == 200


def test_locked_mutations_are_rejected_before_body_parsing_or_validation(
    caplog, security_audit_database
):
    client = TestClient(app)
    requests = [
        (
            "/api/v1/sources",
            "{malformed-json",
            {"Content-Type": "application/json"},
        ),
        (
            "/api/v1/documents",
            "{}",
            {"Content-Type": "application/json"},
        ),
    ]

    with caplog.at_level(
        logging.WARNING, logger="ng_trade_intelligence.security.audit"
    ):
        for path, body, headers in requests:
            response = client.post(path, content=body, headers=headers)
            assert response.status_code == 503, (path, response.text)
            assert response.json()["detail"] == MUTATIONS_DISABLED_DETAIL

    audit_records = [
        record
        for record in caplog.records
        if record.name == "ng_trade_intelligence.security.audit"
        and record.levelno == logging.WARNING
    ]
    assert len(audit_records) == len(requests)
    assert all(
        json.loads(record.getMessage())["route"] in {
            "/api/v1/sources",
            "/api/v1/documents",
        }
        for record in audit_records
    )
    assert all(record.security_audit_persisted is True for record in audit_records)
    with security_audit_database() as session:
        persisted_events = SqlAlchemySecurityAuditRepository(session).list_recent(limit=100)
        assert len(persisted_events) == len(requests)


def test_mutation_lock_still_returns_503_when_audit_database_is_unavailable(
    caplog, monkeypatch
):
    def unavailable_session_factory():
        raise ConnectionError("test database unavailable")

    monkeypatch.setattr(security_audit, "SessionFactory", unavailable_session_factory)
    client = TestClient(app)

    with caplog.at_level(
        logging.WARNING, logger="ng_trade_intelligence.security.audit"
    ):
        response = client.post("/api/v1/sources", content="{not-json")

    assert response.status_code == 503
    assert response.json()["detail"] == MUTATIONS_DISABLED_DETAIL
    warning_records = [
        record
        for record in caplog.records
        if record.name == "ng_trade_intelligence.security.audit"
        and record.levelno == logging.WARNING
    ]
    error_records = [
        record
        for record in caplog.records
        if record.name == "ng_trade_intelligence.security.audit"
        and record.levelno == logging.ERROR
    ]
    assert len(warning_records) == 1
    assert warning_records[0].security_audit_persisted is False
    assert json.loads(warning_records[0].getMessage())["event"] == "mutation_blocked"
    assert len(error_records) == 1
    assert error_records[0].getMessage() == "security_audit_persistence_failed"
    assert error_records[0].security_audit_error_type == "ConnectionError"
