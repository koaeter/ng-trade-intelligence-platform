# Pass 185 — canonical revision-aware requirement candidate discovery

## Objective

Reconcile `GET /api/v1/requirements/candidates` with the canonical evaluator. Candidate discovery must inspect the same active rule-set snapshot and immutable requirement revisions that evaluation uses, rather than the legacy mutable `RequirementModel` catalogue.

## Implementation

The new `RevisionAwareRequirementCandidateService`:

1. Resolves the active rule-set version.
2. Loads only that rule-set's requirement memberships.
3. Resolves each membership to its immutable requirement revision.
4. Rejects missing revisions and requirement/revision identity mismatches.
5. Applies product, HS classification, origin, destination, and effective-date filters against the revision snapshot.
6. Materializes the revision through the same `RequirementRevisionMaterializer` used by evaluation.
7. Sorts and paginates the filtered candidates deterministically.

The API now returns the normal structured requirement scope/evidence fields plus:

- `rule_set_id`
- `rule_set_version`
- `requirement_revision_id`

## Candidate semantics

- Only memberships in the currently active rule-set version are considered.
- Explicit scope mismatches are excluded.
- A scope dimension that is empty in a revision remains unconstrained for discovery, matching the evaluator's scope matching behaviour.
- Requirements with entirely incomplete scope are retained as candidates. The evaluator may return `UNRESOLVED` for them; discovery must not silently discard potentially relevant requirements.
- If `effective_on` is supplied, revisions not effective on that date are excluded.
- Pagination is applied after filtering and deterministic ordering.
- If there is no active rule-set, the endpoint returns an empty list.
- Candidate discovery is not a compliance decision and does not evaluate rule-tree conditions or evidence sufficiency.

## Compatibility and boundaries

The general requirement catalogue list/detail endpoints remain available for inspecting the legacy catalogue. The candidate endpoint no longer uses the legacy `RequirementModel` query and no longer implies that an unversioned catalogue entry belongs to the active rules.

This pass adds no mutation endpoint and does not change the six disabled public mutation routes. Rule-set lifecycle changes remain subject to the existing Keycloak and audit controls.

## Verification

GitHub Actions run [46627940643](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46627940643) completed successfully.

- Fresh PostgreSQL 17 migrations: all 40 revisions applied.
- Development seeds: repeatability and expected record counts verified.
- Canonical revision-aware evaluation: persisted result and trace provenance verified.
- Candidate API: matching and negative-scope PostgreSQL smoke checks passed.
- Ruff and mypy: passed.
- Pytest: **344 passed, 1 skipped, 31 warnings**.

Dedicated application tests cover active rule-set selection, revision identity validation, explicit scope mismatches, incomplete scope retention, effective dates, deterministic pagination, and the no-active-rule-set case. API tests verify that revision provenance is returned.

The existing PostgreSQL CI fixture provides the active rule-set and immutable cocoa-export requirement revision. Its candidate-search smoke checks verify a matching cocoa / HS2022 1801 / NG / DE scenario and a negative HS-code mismatch. CI also runs Ruff, mypy, and the complete test suite.

## Result

Requirement candidate discovery and canonical evaluation now share the same active rule-set and immutable requirement-revision source of truth. This removes the earlier mismatch between legacy catalogue filtering and revision-aware evaluation.
