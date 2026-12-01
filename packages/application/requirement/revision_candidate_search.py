"""Discover requirements from the active immutable rule-set snapshot."""

from datetime import date

from packages.application.requirement.revision_materializer import RequirementRevisionMaterializer


class RevisionAwareRequirementCandidateService:
    """Find candidate requirements from the same snapshot used by evaluation.

    Candidate discovery excludes only explicit scope mismatches. Requirements
    with incomplete scope remain visible so callers do not silently lose
    potentially relevant requirements; the evaluator may mark them UNRESOLVED.
    """

    def __init__(
        self,
        rule_sets,
        memberships,
        revisions,
        products,
        hs_codes,
        countries,
        markets,
    ) -> None:
        self.rule_sets = rule_sets
        self.memberships = memberships
        self.revisions = revisions
        self.materializer = RequirementRevisionMaterializer(
            products, hs_codes, countries, markets
        )

    def find_candidates(
        self,
        *,
        product_id: str | None = None,
        hs_version_id: str | None = None,
        hs_code: str | None = None,
        origin_country_code: str | None = None,
        destination_market_code: str | None = None,
        effective_on: date | None = None,
        limit: int = 100,
        offset: int = 0,
    ):
        active_rule_set = self.rule_sets.get_active()
        if active_rule_set is None:
            return None, []

        candidates = []
        for membership in self.memberships.list_for_rule_set(active_rule_set.id):
            revision = self.revisions.get(membership.requirement_revision)
            if revision is None:
                raise ValueError(
                    "Active rule-set membership references a missing requirement revision: "
                    f"{membership.requirement_revision}"
                )
            if revision.requirement_id != membership.requirement_id:
                raise ValueError(
                    "Active rule-set membership and requirement revision disagree"
                )

            if effective_on is not None and not (
                revision.effective_from <= effective_on
                and (revision.effective_to is None or effective_on <= revision.effective_to)
            ):
                continue

            if product_id is not None and revision.product_ids and (
                product_id not in revision.product_ids
            ):
                continue

            if (hs_version_id is not None or hs_code is not None) and revision.hs_codes:
                matching_hs = any(
                    (hs_version_id is None or version == hs_version_id)
                    and (hs_code is None or code == hs_code)
                    for version, code in revision.hs_codes
                )
                if not matching_hs:
                    continue

            if origin_country_code is not None and revision.origin_country_codes and (
                origin_country_code not in revision.origin_country_codes
            ):
                continue

            if destination_market_code is not None and revision.destination_market_codes and (
                destination_market_code not in revision.destination_market_codes
            ):
                continue

            requirement = self.materializer.materialize(revision)
            candidates.append((revision, requirement))

        candidates.sort(key=lambda item: (item[0].requirement_id, item[0].id))
        return active_rule_set, [
            (revision, requirement)
            for revision, requirement in candidates[offset : offset + limit]
        ]
