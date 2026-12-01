from datetime import date
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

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



def test_read_only_scenario_traces_include_revision_provenance(monkeypatch) -> None:
    import apps.api.main as api

    monkeypatch.setattr(api, "SqlAlchemyExportScenarioRepository", lambda session: object())
    monkeypatch.setattr(api, "get_scenario", lambda repository, scenario_id: object())

    class TraceRepository:
        def __init__(self, session):
            self.request = None

        def list_for_scenario(self, scenario_id, limit=None, offset=0):
            self.request = (scenario_id, limit, offset)
            return [
                SimpleNamespace(
                    scenario_id=scenario_id,
                    requirement_id="requirement-1",
                    scenario_date=date(2026, 11, 30),
                    temporal_result=SimpleNamespace(value="TRUE"),
                    scope_result=SimpleNamespace(value="TRUE"),
                    condition_result=SimpleNamespace(value="TRUE"),
                    evidence_result=SimpleNamespace(value="APPLICABLE"),
                    final_result=SimpleNamespace(value="APPLICABLE"),
                    rule_set_id="rule-set-1",
                    requirement_revision_id="requirement-1:revision-1",
                    rule_set_version="RULES-1",
                )
            ]

    monkeypatch.setattr(api, "SqlAlchemyApplicabilityTraceRepository", TraceRepository)
    response = api.get_export_scenario_traces(
        "scenario-1", limit=25, offset=10, session=object()
    )

    assert len(response) == 1
    trace = response[0]
    assert trace.scenario_id == "scenario-1"
    assert trace.requirement_id == "requirement-1"
    assert trace.scenario_date == date(2026, 11, 30)
    assert trace.final_result == "APPLICABLE"
    assert trace.rule_set_id == "rule-set-1"
    assert trace.requirement_revision_id == "requirement-1:revision-1"
    assert trace.rule_set_version == "RULES-1"


def test_read_only_scenario_traces_return_404_for_unknown_scenario(monkeypatch) -> None:
    import apps.api.main as api

    monkeypatch.setattr(api, "SqlAlchemyExportScenarioRepository", lambda session: object())
    monkeypatch.setattr(api, "get_scenario", lambda repository, scenario_id: None)

    with pytest.raises(HTTPException) as exc_info:
        api.get_export_scenario_traces("missing", session=object())

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Export scenario not found"
