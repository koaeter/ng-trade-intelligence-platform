from collections import Counter

from packages.application.requirement.candidate_repositories import (
    RequirementCandidateRepository,
)
from packages.application.requirement.condition_repositories import (
    RequirementConditionCandidateRepository,
)
from packages.application.requirement.rule_authoring import (
    RequirementRuleAuthoringService,
)
from packages.domain.requirement.candidates import RequirementCandidateStatus
from packages.domain.requirement.rule_tree import (
    ConditionGroup,
    ConditionLeaf,
    ConditionNode,
)


class AuthorCandidateConditionTree:
    """Bind reviewed condition proposals to an explicitly authored rule tree."""

    def __init__(
        self,
        candidates: RequirementCandidateRepository,
        conditions: RequirementConditionCandidateRepository,
        rule_authoring: RequirementRuleAuthoringService,
    ) -> None:
        self.candidates = candidates
        self.conditions = conditions
        self.rule_authoring = rule_authoring

    def author(
        self,
        candidate_id: str,
        rule_set_id: str,
        requirement_id: str,
        revision_id: str,
        tree: ConditionNode,
    ):
        candidate = self.candidates.get(candidate_id)
        if candidate is None:
            raise ValueError("Requirement candidate does not exist")
        if candidate.status is not RequirementCandidateStatus.REVIEWED:
            raise ValueError("Only a reviewed candidate can supply rule conditions")

        proposed = self.conditions.list_for_candidate(candidate_id)
        if not proposed:
            raise ValueError("Candidate has no structured condition proposals")

        def identity(condition):
            return (
                condition.candidate_id,
                condition.field,
                condition.operator,
                condition.value,
            )

        leaves = []

        def inspect(node: ConditionNode) -> None:
            if isinstance(node, ConditionLeaf):
                leaves.append(node.condition)
                return
            if not node.children:
                raise ValueError("Condition groups must contain at least one child")
            if node.operator.value == "NOT" and len(node.children) != 1:
                raise ValueError("NOT condition groups must contain exactly one child")
            for child in node.children:
                inspect(child)

        inspect(tree)
        if any(item.candidate_id != candidate_id for item in leaves):
            raise ValueError("Rule tree contains a condition from another candidate")
        if Counter(map(identity, leaves)) != Counter(map(identity, proposed)):
            raise ValueError(
                "Rule tree leaves must match every proposed condition exactly once"
            )

        # Grouping is supplied by the author; no implicit AND/OR semantics are added.
        return self.rule_authoring.add_tree(
            rule_set_id,
            requirement_id,
            revision_id,
            tree,
        )
