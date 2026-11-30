from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from apps.api.main import MUTATIONS_DISABLED_DETAIL, app
from infrastructure.database.security_audit_repositories import (
    SqlAlchemySecurityAuditRepository,
)


def test_create_export_scenario_is_temporarily_disabled(security_audit_database) -> None:
    client = TestClient(app)
    response = client.post(
        "/api/v1/export-scenarios",
        json={"product_id": "p", "hs_code": "1801"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == MUTATIONS_DISABLED_DETAIL
    with security_audit_database() as session:
        events = SqlAlchemySecurityAuditRepository(session).list_recent(limit=10)
        assert len(events) == 1
        assert events[0].route_template == "/api/v1/export-scenarios"


def test_scenario_creation_lock_precedes_request_validation(
    security_audit_database,
) -> None:
    client = TestClient(app)
    response = client.post(
        "/api/v1/export-scenarios",
        json={
            "product_id": "p",
            "hs_version_id": "HS2022",
            "hs_code": "1801",
            "origin_country_code": "NG",
            "destination_market_code": "DE",
        },
    )

    assert response.status_code == 503
    assert response.json()["detail"] == MUTATIONS_DISABLED_DETAIL
    with security_audit_database() as session:
        events = SqlAlchemySecurityAuditRepository(session).list_recent(limit=10)
        assert len(events) == 1
        assert events[0].route_template == "/api/v1/export-scenarios"


def test_evaluation_endpoint_uses_revision_aware_service(monkeypatch) -> None:
    import apps.api.main as api

    for name in (
        "SqlAlchemyExportScenarioRepository",
        "SqlAlchemyRuleSetVersionRepository",
        "SqlAlchemyRuleSetMembershipRepository",
        "SqlAlchemyRequirementRevisionRepository",
        "SqlAlchemyRequirementRuleNodeRepository",
        "SqlAlchemyProductRepository",
        "SqlAlchemyHSCodeRepository",
        "SqlAlchemyCountryRepository",
        "SqlAlchemyMarketRepository",
        "SqlAlchemyEvidenceRepository",
        "SqlAlchemyApplicabilityEvaluationRepository",
        "SqlAlchemyApplicabilityTraceRepository",
    ):
        monkeypatch.setattr(api, name, lambda session: object())

    class Session:
        def commit(self):
            self.committed = True

    class Service:
        def __init__(self, *repositories):
            self.repository_count = len(repositories)

        def evaluate(self, scenario_id):
            return [
                SimpleNamespace(
                    scenario_id=scenario_id,
                    requirement_id="r1",
                    result=SimpleNamespace(value="APPLICABLE"),
                    rule_set_version="2026.09.23.1",
                    evidence=(),
                )
            ]

    monkeypatch.setattr(api, "RevisionAwareEvaluationService", Service)
    session = Session()
    result = api.evaluate_export_scenario("scenario-1", session)

    assert result[0].scenario_id == "scenario-1"
    assert result[0].rule_set_version == "2026.09.23.1"
    assert session.committed is True
