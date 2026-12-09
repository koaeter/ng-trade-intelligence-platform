from datetime import date

import pytest

from packages.application.requirement.attach_scope_to_candidate import (
    AttachRequirementScopeToCandidate,
)
from packages.application.requirement.scope_candidates import (
    RequirementScopeCandidateService,
)
from packages.domain.requirement.candidates import (
    RequirementCandidate,
    RequirementCandidateStatus,
)
from packages.domain.requirement.scope_candidates import RequirementScopeCandidate


class Candidates:
    def __init__(self, candidate=None):
        self.candidate = candidate

    def get(self, candidate_id):
        if self.candidate is None or self.candidate.id != candidate_id:
            return None
        return self.candidate


class Scopes:
    def __init__(self, scope=None):
        self.scope = scope
        self.added = []

    def get(self, candidate_id):
        if self.scope is None or self.scope.candidate_id != candidate_id:
            return None
        return self.scope

    def add(self, scope):
        self.added.append(scope)
        self.scope = scope


def make_candidate(status=RequirementCandidateStatus.EXTRACTED):
    return RequirementCandidate(
        "requirement-candidate-1",
        "provision-1",
        "document-1",
        "Export certificate",
        "An exporter must obtain a certificate.",
        status,
    )


def make_service(candidate, scopes):
    return AttachRequirementScopeToCandidate(
        Candidates(candidate),
        scopes,
        RequirementScopeCandidateService(),
    )


def test_attach_requirement_scope_normalizes_and_persists():
    scopes = Scopes()
    result = make_service(make_candidate(), scopes).execute(
        "requirement-candidate-1",
        product_ids=("p2", "p1", "p1"),
        hs_codes=(("HS2022", "1801"),),
        origin_country_codes=("ng",),
        destination_market_codes=("EU",),
        effective_from=date(2026, 1, 1),
        conditions=(" processing history ",),
    )

    assert result.product_ids == ("p1", "p2")
    assert result.origin_country_codes == ("NG",)
    assert result.conditions == ("processing history",)
    assert scopes.added == [result]


def test_attach_requirement_scope_is_idempotent():
    candidate = make_candidate()
    existing = RequirementScopeCandidate(
        candidate.id,
        product_ids=("p1",),
        hs_codes=(),
        origin_country_codes=(),
        destination_market_codes=(),
        effective_from=None,
        effective_to=None,
        conditions=(),
        scope_is_general=True,
    )
    scopes = Scopes(existing)

    result = make_service(candidate, scopes).execute(
        candidate.id,
        product_ids=("p1",),
    )

    assert result == existing
    assert scopes.added == []


def test_conflicting_scope_is_rejected_without_overwrite():
    candidate = make_candidate()
    existing = RequirementScopeCandidate(
        candidate.id, ("p1",), (), (), (), None, None, ()
    )
    scopes = Scopes(existing)

    with pytest.raises(ValueError, match="conflicts"):
        make_service(candidate, scopes).execute(candidate.id, product_ids=("p2",))

    assert scopes.added == []


def test_missing_candidate_is_rejected():
    with pytest.raises(ValueError, match="does not exist"):
        make_service(None, Scopes()).execute("missing")


def test_terminal_candidate_cannot_receive_new_scope():
    candidate = make_candidate(RequirementCandidateStatus.ACCEPTED)

    with pytest.raises(ValueError, match="Terminal"):
        make_service(candidate, Scopes()).execute(candidate.id)
