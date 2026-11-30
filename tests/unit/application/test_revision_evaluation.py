from datetime import date

import pytest

from packages.application.scenarios.revision_evaluation import RevisionAwareEvaluationService
from packages.domain.catalog.models import Country, HSCode, Market, Product
from packages.domain.evidence.models import Evidence
from packages.domain.requirement.revisions import RequirementRevision
from packages.domain.requirement.rule_set_membership import RuleSetRequirementMembership
from packages.domain.requirement.rule_sets import RuleSetStatus, RuleSetVersion
from packages.domain.scenario.models import ExportScenario


def scenario():
    return ExportScenario(
        "s1", Product("p1", "Product"), HSCode("HS2022", "1801", "Cocoa"),
        Country("NG", "Nigeria"), Market("DE", "Germany", "DE"), date(2026, 9, 21),
    )


class Scenarios:
    def get(self, key):
        return scenario()


class RuleSets:
    def get_active(self):
        from datetime import datetime, timezone
        return RuleSetVersion("rs1", "2026.09.23.1", RuleSetStatus.ACTIVE, datetime.now(timezone.utc))


class Memberships:
    def list_for_rule_set(self, key):
        return [RuleSetRequirementMembership("rs1", "r1", "r1:1")]


class Revisions:
    def get(self, key):
        return RequirementRevision(
            "r1:1", "r1", "1", "General", date(2026, 1, 1), None,
            ("p1",), (("HS2022", "1801"),), ("NG",), ("DE",), ("e1",), False,
        )


class Products:
    def get(self, key):
        return Product("p1", "Product")


class HS:
    def get(self, version, code):
        return HSCode(version, code, "Cocoa")


class Countries:
    def get(self, key):
        return Country("NG", "Nigeria")


class Markets:
    def get(self, key):
        return Market("DE", "Germany", "DE")


class Evidence:
    def get(self, key):
        return EvidenceValue


EvidenceValue = EvidenceRecord = EvidenceItem = None


class EvidenceRepo:
    def get(self, key):
        return EvidenceObject()


class EvidenceObject:
    id = "e1"
    evidence_type = "PROVISION"
    source_id = "s1"
    locator = "page=1"
    excerpt = "text"
    verified = True
    document_id = "d1"
    provision_id = "p1"


class RuleNodes:
    def __init__(self):
        self.requested_revisions = []

    def list_for_revision(self, key):
        self.requested_revisions.append(key)
        return []

    def list_for_requirement(self, key):
        raise AssertionError("Revision-aware evaluation must not load nodes by requirement ID")


class Evaluations:
    def add(self, value):
        self.value = value


class Traces:
    def add(self, value, version):
        self.value = value
        self.version = version


def test_revision_aware_service_uses_rule_set_revision():
    rule_nodes = RuleNodes()
    evaluations = Evaluations()
    traces = Traces()
    service = RevisionAwareEvaluationService(
        Scenarios(), RuleSets(), Memberships(), Revisions(), rule_nodes,
        Products(), HS(), Countries(), Markets(), EvidenceRepo(), evaluations, traces,
    )
    result = service.evaluate("s1")
    assert result[0].result.value == "APPLICABLE"
    assert result[0].rule_set_version == "2026.09.23.1"
    assert rule_nodes.requested_revisions == ["r1:1"]
    assert traces.value.rule_set_id == "rs1"
    assert traces.value.requirement_revision_id == "r1:1"
    assert traces.version == "2026.09.23.1"



def test_revision_aware_service_rejects_mismatched_membership():
    class MismatchedMemberships:
        def list_for_rule_set(self, key):
            return [RuleSetRequirementMembership("rs1", "r2", "r1:1")]

    service = RevisionAwareEvaluationService(
        Scenarios(), RuleSets(), MismatchedMemberships(), Revisions(), RuleNodes(),
        Products(), HS(), Countries(), Markets(), EvidenceRepo(), Evaluations(), Traces(),
    )

    with pytest.raises(ValueError, match="membership and requirement revision disagree"):
        service.evaluate("s1")



def test_inactive_revision_skips_evidence_and_rule_reads():
    class ExpiredRevisions:
        def get(self, key):
            return RequirementRevision(
                "r1:1", "r1", "1", "Expired", date(2020, 1, 1), date(2025, 12, 31),
                ("p1",), (("HS2022", "1801"),), ("NG",), ("DE",), ("e1",), False,
            )

    class ForbiddenEvidence:
        def get(self, key):
            raise AssertionError("Inactive requirements must not load evidence")

    class ForbiddenRuleNodes:
        def list_for_revision(self, key):
            raise AssertionError("Inactive requirements must not load rule nodes")

        def list_for_requirement(self, key):
            raise AssertionError("Revision-aware evaluation must not load by requirement ID")

    evaluations = Evaluations()
    traces = Traces()
    service = RevisionAwareEvaluationService(
        Scenarios(), RuleSets(), Memberships(), ExpiredRevisions(), ForbiddenRuleNodes(),
        Products(), HS(), Countries(), Markets(), ForbiddenEvidence(), evaluations, traces,
    )

    result = service.evaluate("s1")

    assert result[0].result.value == "NOT_APPLICABLE"
    assert result[0].evidence == ()
    assert evaluations.value == result[0]
    assert traces.value.final_result.value == "NOT_APPLICABLE"



def test_revision_aware_service_rejects_empty_active_rule_set():
    class EmptyMemberships:
        def list_for_rule_set(self, key):
            return []

    service = RevisionAwareEvaluationService(
        Scenarios(), RuleSets(), EmptyMemberships(), Revisions(), RuleNodes(),
        Products(), HS(), Countries(), Markets(), EvidenceRepo(), Evaluations(), Traces(),
    )

    with pytest.raises(ValueError, match="Active rule set contains no requirement memberships"):
        service.evaluate("s1")
