from packages.application.requirement.author_candidate_conditions import (
    AuthorCandidateConditionTree,
)
from packages.domain.requirement.candidates import (
    RequirementCandidate,
    RequirementCandidateStatus,
)
from packages.domain.requirement.conditions import (
    RequirementConditionCandidate,
    RequirementConditionField,
    RequirementConditionOperator,
)
from packages.domain.requirement.rule_tree import (
    ConditionGroup,
    ConditionGroupOperator,
    ConditionLeaf,
)


class Candidates:
    def __init__(self, status=RequirementCandidateStatus.REVIEWED):
        self.value = RequirementCandidate(
            "candidate-1", "provision-1", "document-1", "Certificate", "Text", status
        )

    def get(self, candidate_id):
        return self.value if candidate_id == self.value.id else None


class Conditions:
    def __init__(self, values):
        self.values = values

    def list_for_candidate(self, candidate_id):
        return self.values


class RuleAuthoring:
    def __init__(self):
        self.calls = []

    def add_tree(self, *args):
        self.calls.append(args)
        return ["authored-node"]


def condition(candidate_id="candidate-1", value="true"):
    return RequirementConditionCandidate(
        candidate_id,
        RequirementConditionField.CERTIFICATE_AVAILABLE,
        RequirementConditionOperator.EQUALS,
        value,
    )


def build(values=None, status=RequirementCandidateStatus.REVIEWED):
    authoring = RuleAuthoring()
    service = AuthorCandidateConditionTree(
        Candidates(status),
        Conditions([condition()] if values is None else values),
        authoring,
    )
    return service, authoring


def test_authors_only_explicit_tree_matching_all_proposals():
    service, authoring = build()
    tree = ConditionGroup(
        ConditionGroupOperator.AND,
        (ConditionLeaf(condition()),),
    )

    result = service.author("candidate-1", "rules-v1", "req-1", "rev-1", tree)

    assert result == ["authored-node"]
    assert authoring.calls == [("rules-v1", "req-1", "rev-1", tree)]


def test_rejects_unreviewed_candidate():
    service, authoring = build(status=RequirementCandidateStatus.EXTRACTED)
    tree = ConditionLeaf(condition())

    try:
        service.author("candidate-1", "rules-v1", "req-1", "rev-1", tree)
    except ValueError as error:
        assert "reviewed candidate" in str(error)
    else:
        raise AssertionError("Expected unreviewed candidate to be rejected")
    assert authoring.calls == []


def test_rejects_missing_or_extra_condition_leaves():
    service, authoring = build()
    tree = ConditionLeaf(condition(value="false"))

    try:
        service.author("candidate-1", "rules-v1", "req-1", "rev-1", tree)
    except ValueError as error:
        assert "match every proposed condition" in str(error)
    else:
        raise AssertionError("Expected mismatched leaves to be rejected")
    assert authoring.calls == []


def test_rejects_condition_from_another_candidate():
    service, authoring = build()
    tree = ConditionLeaf(condition(candidate_id="other-candidate"))

    try:
        service.author("candidate-1", "rules-v1", "req-1", "rev-1", tree)
    except ValueError as error:
        assert "another candidate" in str(error)
    else:
        raise AssertionError("Expected foreign condition to be rejected")
    assert authoring.calls == []


def test_rejects_not_group_with_multiple_children():
    service, authoring = build()
    tree = ConditionGroup(
        ConditionGroupOperator.NOT,
        (ConditionLeaf(condition()), ConditionLeaf(condition())),
    )

    try:
        service.author("candidate-1", "rules-v1", "req-1", "rev-1", tree)
    except ValueError as error:
        assert "exactly one child" in str(error)
    else:
        raise AssertionError("Expected malformed NOT group to be rejected")
    assert authoring.calls == []
