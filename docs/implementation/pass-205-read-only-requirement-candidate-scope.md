# Pass 205 — Read-only requirement-candidate scope catalogue

## Objective

Expose structured scope proposals attached to requirement candidates so reviewers and read-only clients can inspect the product, HS-code, origin, destination, date, and condition data without changing it.

## Changes

Added:

`GET /api/v1/requirement-candidates/{candidate_id}/scope`

The route:

- Verifies that the requirement candidate exists.
- Retrieves the attached scope proposal through the existing repository.
- Returns 404 for an unknown candidate or a candidate with no attached scope.
- Returns normalized product IDs, HS-code/version pairs, origin-country codes, destination-market codes, effective dates, and conditions.
- Does not infer missing scope or mutate candidate state.

Regression tests cover successful retrieval, normalization, and missing scope.

## Governance boundaries

- The returned scope is a proposal, not an approved applicability rule.
- The route does not mark scope as reviewed.
- It does not accept or reject the requirement candidate.
- It does not create an authoritative Requirement or immutable revision.
- It does not add or activate rule-set memberships.
- No mutation route is added; the six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.

## Verification

GitHub Actions run [48282891738](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48282891738) completed successfully.

- Fresh PostgreSQL 17 migration chain through revision 0042: passed.
- Nigerian source registry and development seed checks: passed.
- Canonical revision-aware evaluation harness: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed with no issues in 26 source files.
- Pytest: **409 passed, 1 skipped, 31 warnings**.

## Result

The read-only requirement-candidate API now exposes both the proposed obligation and its structured scope. This gives downstream review interfaces the information needed to inspect candidate scope while preserving the separate human-review and rule-authoring boundaries.
