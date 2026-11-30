"""Run the canonical revision-aware evaluation against a fictional dev fixture.

This script is for an isolated development database only. It does not expose or
call any public mutation API endpoint and must never be run against production.
"""
from datetime import UTC, date, datetime

from infrastructure.database.repositories import (
    SqlAlchemyApplicabilityEvaluationRepository,
    SqlAlchemyApplicabilityTraceRepository,
    SqlAlchemyCountryRepository,
    SqlAlchemyEvidenceRepository,
    SqlAlchemyExportScenarioRepository,
    SqlAlchemyHSCodeRepository,
    SqlAlchemyMarketRepository,
    SqlAlchemyProductRepository,
    SqlAlchemyRequirementRepository,
    SqlAlchemyRequirementRevisionRepository,
    SqlAlchemyRequirementRuleNodeRepository,
    SqlAlchemyRuleSetAuditRepository,
    SqlAlchemyRuleSetMembershipRepository,
    SqlAlchemyRuleSetVersionRepository,
)
from infrastructure.database.session import SessionFactory
from packages.application.requirement.revision_service import RequirementRevisionService
from packages.application.requirement.rule_set_service import RuleSetVersionService
from packages.application.requirement.rule_set_validation import RuleSetPublicationValidator
from packages.application.scenarios.revision_evaluation import RevisionAwareEvaluationService
from packages.domain.requirement.conditions import (
    RequirementConditionField,
    RequirementConditionOperator,
)
from packages.domain.requirement.rule_set_membership import RuleSetRequirementMembership
from packages.domain.requirement.rule_nodes import (
    RequirementRuleNode,
    RequirementRuleNodeType,
)
from packages.domain.requirement.rule_sets import RuleSetStatus, RuleSetVersion
from packages.domain.requirement.rule_tree import ConditionGroupOperator
from packages.domain.scenario.models import ExportScenario


REQUIREMENT_ID = "dev-export-document-requirement"
REVISION_ID = "dev-export-document-requirement:demo-1"
RULE_SET_ID = "development-rule-set-v1"
RULE_SET_VERSION = "DEMO-2026.11.30.1"
SCENARIO_ID = "development-cocoa-ng-de-scenario"
ACTOR = "development-fixture-seeder"


def run_demo() -> None:
    with SessionFactory() as session:
        requirements = SqlAlchemyRequirementRepository(session)
        revisions = SqlAlchemyRequirementRevisionRepository(session)
        rule_sets = SqlAlchemyRuleSetVersionRepository(session)
        memberships = SqlAlchemyRuleSetMembershipRepository(session)
        rule_nodes = SqlAlchemyRequirementRuleNodeRepository(session)
        audit = SqlAlchemyRuleSetAuditRepository(session)
        products = SqlAlchemyProductRepository(session)
        hs_codes = SqlAlchemyHSCodeRepository(session)
        countries = SqlAlchemyCountryRepository(session)
        markets = SqlAlchemyMarketRepository(session)
        evidence = SqlAlchemyEvidenceRepository(session)
        scenarios = SqlAlchemyExportScenarioRepository(session)
        evaluations = SqlAlchemyApplicabilityEvaluationRepository(session)
        traces = SqlAlchemyApplicabilityTraceRepository(session)

        requirement = requirements.get(REQUIREMENT_ID)
        if requirement is None:
            raise RuntimeError("Run seed_regulatory_fixture.py before this demo.")

        revision = revisions.get(REVISION_ID)
        if revision is None:
            revision = RequirementRevisionService().snapshot(requirement, "demo-1")
            revisions.add(revision)

        if not rule_nodes.list_for_revision(REVISION_ID):
            rule_nodes.add(
                RequirementRuleNode(
                    "development-cocoa-rule-root",
                    REQUIREMENT_ID,
                    REVISION_ID,
                    None,
                    0,
                    RequirementRuleNodeType.GROUP,
                    group_operator=ConditionGroupOperator.AND,
                )
            )
            rule_nodes.add(
                RequirementRuleNode(
                    "development-cocoa-certificate-condition",
                    REQUIREMENT_ID,
                    REVISION_ID,
                    "development-cocoa-rule-root",
                    0,
                    RequirementRuleNodeType.CONDITION,
                    field=RequirementConditionField.CERTIFICATE_AVAILABLE,
                    operator=RequirementConditionOperator.EQUALS,
                    value="TRUE",
                )
            )

        rule_set = rule_sets.get(RULE_SET_ID)
        if rule_set is None:
            rule_set = RuleSetVersion(
                RULE_SET_ID,
                RULE_SET_VERSION,
                RuleSetStatus.DRAFT,
                datetime.now(UTC),
            )
            rule_sets.add(rule_set)
            memberships.add(
                RuleSetRequirementMembership(RULE_SET_ID, REQUIREMENT_ID, REVISION_ID)
            )
        elif rule_set.version != RULE_SET_VERSION:
            raise RuntimeError("Development rule-set ID is already used by another version.")

        rule_set_memberships = memberships.list_for_rule_set(RULE_SET_ID)
        if not rule_set_memberships:
            memberships.add(
                RuleSetRequirementMembership(RULE_SET_ID, REQUIREMENT_ID, REVISION_ID)
            )
        elif rule_set_memberships != [
            RuleSetRequirementMembership(RULE_SET_ID, REQUIREMENT_ID, REVISION_ID)
        ]:
            raise RuntimeError("Development rule set has unexpected requirement memberships.")

        active_before = rule_sets.get_active()
        if active_before is not None and active_before.id != RULE_SET_ID:
            # Migration 0017 creates an empty "initial" rule set so a new
            # installation has an explicit active version. In this isolated
            # development database only, retire that empty bootstrap version.
            if (
                active_before.id == "rule-set-initial"
                and not memberships.list_for_rule_set(active_before.id)
            ):
                rule_sets.set_status(active_before.id, RuleSetStatus.RETIRED)
            else:
                raise RuntimeError(
                    "Refusing to replace another populated active rule set "
                    "with a development fixture."
                )

        validator = RuleSetPublicationValidator(
            memberships, revisions, rule_nodes, products, hs_codes, countries, markets
        )
        lifecycle = RuleSetVersionService(
            rule_sets,
            validator,
            audit_repository=audit,
            actor_subject=ACTOR,
        )
        if rule_set.status == RuleSetStatus.DRAFT:
            lifecycle.validate(RULE_SET_ID)
            lifecycle.publish(RULE_SET_ID)
            lifecycle.activate(RULE_SET_ID)
        elif rule_set.status == RuleSetStatus.VALIDATED:
            lifecycle.publish(RULE_SET_ID)
            lifecycle.activate(RULE_SET_ID)
        elif rule_set.status == RuleSetStatus.PUBLISHED:
            lifecycle.activate(RULE_SET_ID)
        elif rule_set.status != RuleSetStatus.ACTIVE:
            raise RuntimeError("Development rule set is retired and cannot be reused.")

        active = rule_sets.get_active()
        if active is None or active.id != RULE_SET_ID:
            raise RuntimeError(
                "Refusing to evaluate: the development fixture is not the active rule set."
            )

        scenario = scenarios.get(SCENARIO_ID)
        if scenario is None:
            product = products.get("cocoa")
            hs_code = hs_codes.get("HS2022", "1801")
            origin = countries.get("NG")
            destination = markets.get("DE")
            if None in (product, hs_code, origin, destination):
                raise RuntimeError("Master-data seed is incomplete.")
            scenario = ExportScenario(
                SCENARIO_ID,
                product,
                hs_code,
                origin,
                destination,
                date(2026, 11, 30),
            )
            scenarios.add(scenario)

        session.commit()

        existing_traces = traces.list_for_scenario(SCENARIO_ID)
        existing_evaluations = evaluations.list_for_scenario(SCENARIO_ID)
        if existing_traces or existing_evaluations:
            if len(existing_traces) != 1 or len(existing_evaluations) != 1:
                raise RuntimeError("Demo scenario has an unexpected evaluation history.")
            trace = existing_traces[0]
            if (
                trace.rule_set_id != RULE_SET_ID
                or trace.requirement_revision_id != REVISION_ID
                or trace.final_result.value != "APPLICABLE"
            ):
                raise RuntimeError("Existing demo trace does not match the expected fixture.")
            print("Revision-aware demo already evaluated; persisted trace verified.")
            return

        service = RevisionAwareEvaluationService(
            scenarios,
            rule_sets,
            memberships,
            revisions,
            rule_nodes,
            products,
            hs_codes,
            countries,
            markets,
            evidence,
            evaluations,
            traces,
        )
        result = service.evaluate(
            SCENARIO_ID,
            facts={"CERTIFICATE_AVAILABLE": "TRUE"},
        )
        if len(result) != 1 or result[0].result.value != "APPLICABLE":
            raise RuntimeError(f"Unexpected demo evaluation result: {result!r}")
        if tuple(item.id for item in result[0].evidence) != ("evidence-dev-001",):
            raise RuntimeError("Expected verified development evidence was not attached.")

        session.commit()

        persisted = traces.list_for_scenario(SCENARIO_ID)
        if (
            len(persisted) != 1
            or persisted[0].rule_set_id != RULE_SET_ID
            or persisted[0].requirement_revision_id != REVISION_ID
            or persisted[0].final_result.value != "APPLICABLE"
        ):
            raise RuntimeError("Post-commit evaluation trace verification failed.")
        print(
            "PASS canonical revision-aware PostgreSQL evaluation: "
            f"scenario={SCENARIO_ID}, rule_set={RULE_SET_VERSION}, "
            f"revision={REVISION_ID}, result={persisted[0].final_result.value}"
        )


if __name__ == "__main__":
    run_demo()
