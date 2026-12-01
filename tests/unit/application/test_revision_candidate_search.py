from datetime import date, datetime, timezone

from packages.application.requirement.revision_candidate_search import (
    RevisionAwareRequirementCandidateService,
)
from packages.domain.catalog.models import Country, HSCode, Market, Product
from packages.domain.requirement.revisions import RequirementRevision
from packages.domain.requirement.rule_set_membership import RuleSetRequirementMembership
from packages.domain.requirement.rule_sets import RuleSetStatus, RuleSetVersion


ACTIVE = RuleSetVersion(
    "active-rules",
    "RULES-2026.12",
    RuleSetStatus.ACTIVE,
    datetime(2026, 12, 1, tzinfo=timezone.utc),
)


class RuleSets:
    def __init__(self, active=ACTIVE):
        self.active = active

    def get_active(self):
        return self.active


class Memberships:
    def __init__(self, memberships):
        self.memberships = memberships
        self.requested_rule_set = None

    def list_for_rule_set(self, rule_set_id):
        self.requested_rule_set = rule_set_id
        return self.memberships


class Revisions:
    def __init__(self, revisions):
        self.revisions = revisions

    def get(self, revision_id):
        return self.revisions.get(revision_id)


class Products:
    def get(self, product_id):
        return Product(product_id, product_id.title())


class HS:
    def get(self, version_id, code):
        return HSCode(version_id, code, f"HS {code}")


class Countries:
    def get(self, code):
        return Country(code, code)


class Markets:
    def get(self, code):
        return Market(code, code, code)


def revision(
    requirement_id,
    revision_id,
    *,
    products=("cocoa",),
    hs_codes=(("HS2022", "1801"),),
    origins=("NG",),
    destinations=("DE",),
    effective_from=date(2026, 1, 1),
    effective_to=None,
    scope_is_general=False,
):
    return RequirementRevision(
        revision_id,
        requirement_id,
        "1",
        f"Requirement {requirement_id}",
        effective_from,
        effective_to,
        products,
        hs_codes,
        origins,
        destinations,
        ("evidence-1",),
        scope_is_general,
    )


def service(revisions, memberships=None, active=ACTIVE):
    values = revisions or {}
    membership_values = memberships or [
        RuleSetRequirementMembership(ACTIVE.id, item.requirement_id, item.id)
        for item in values.values()
    ]
    membership_repo = Memberships(membership_values)
    candidate_service = RevisionAwareRequirementCandidateService(
        RuleSets(active),
        membership_repo,
        Revisions(values),
        Products(),
        HS(),
        Countries(),
        Markets(),
    )
    return candidate_service, membership_repo


def test_candidates_are_loaded_only_from_active_rule_set_memberships():
    rev = revision("requirement-1", "requirement-1:r1")
    candidate_service, membership_repo = service({rev.id: rev})

    rule_set, candidates = candidate_service.find_candidates(
        product_id="cocoa",
        hs_version_id="HS2022",
        hs_code="1801",
        origin_country_code="NG",
        destination_market_code="DE",
        effective_on=date(2026, 12, 1),
    )

    assert rule_set == ACTIVE
    assert membership_repo.requested_rule_set == ACTIVE.id
    assert len(candidates) == 1
    selected_revision, requirement = candidates[0]
    assert selected_revision.id == rev.id
    assert requirement.id == rev.requirement_id


def test_candidate_search_excludes_explicit_scope_mismatches():
    matching = revision("match", "match:r1")
    mismatched = revision("mismatch", "mismatch:r1", products=("coffee",))
    candidate_service, _ = service(
        {matching.id: matching, mismatched.id: mismatched}
    )

    _, candidates = candidate_service.find_candidates(product_id="cocoa")

    assert [requirement.id for _, requirement in candidates] == ["match"]


def test_candidate_search_retains_incomplete_scope_for_human_or_evaluator_review():
    incomplete = revision(
        "incomplete",
        "incomplete:r1",
        products=(),
        hs_codes=(),
        origins=(),
        destinations=(),
        scope_is_general=False,
    )
    candidate_service, _ = service({incomplete.id: incomplete})

    _, candidates = candidate_service.find_candidates(
        product_id="cocoa",
        hs_code="1801",
        origin_country_code="NG",
        destination_market_code="DE",
    )

    assert [requirement.id for _, requirement in candidates] == ["incomplete"]


def test_candidate_search_filters_effective_date_and_paginates_after_filtering():
    first = revision("a", "a:r1")
    second = revision("b", "b:r1", effective_from=date(2027, 1, 1))
    third = revision("c", "c:r1")
    candidate_service, _ = service(
        {item.id: item for item in (third, second, first)}
    )

    _, candidates = candidate_service.find_candidates(
        effective_on=date(2026, 12, 1),
        limit=1,
        offset=1,
    )

    assert [requirement.id for _, requirement in candidates] == ["c"]


def test_candidate_search_returns_empty_when_no_active_rule_set_exists():
    rev = revision("requirement-1", "requirement-1:r1")
    candidate_service, _ = service({rev.id: rev}, active=None)

    rule_set, candidates = candidate_service.find_candidates()

    assert rule_set is None
    assert candidates == []


def test_candidate_search_rejects_membership_revision_mismatch():
    rev = revision("requirement-1", "requirement-1:r1")
    membership = RuleSetRequirementMembership(ACTIVE.id, "different-requirement", rev.id)
    candidate_service, _ = service({rev.id: rev}, [membership])

    try:
        candidate_service.find_candidates()
    except ValueError as error:
        assert "membership and requirement revision disagree" in str(error)
    else:
        raise AssertionError("Mismatched membership must be rejected")
