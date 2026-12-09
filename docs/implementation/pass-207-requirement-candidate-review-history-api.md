# Pass 207 — Read-only requirement-candidate review history

## Objective

Expose the append-only human review history for requirement candidates, including the decision recorded for each new review event.

## Changes

Added:

`GET /api/v1/requirement-candidates/{candidate_id}/reviews?limit={limit}&offset={offset}`

The endpoint:

- Verifies the candidate exists and returns 404 when it does not.
- Uses the review-history repository with stable timestamp/ID ordering and bounded pagination.
- Returns reviewer reference, scope-review flag, review timestamp, and decision.
- Returns a nullable decision for legacy events created before migration 0043, because those decisions were never stored and cannot be reconstructed.

## Governance boundaries

- The route is GET-only.
- Review events remain append-only under PostgreSQL protections from migration 0043.
- The endpoint does not change candidate status or create a Requirement.
- ACCEPTED remains reserved for the later authoritative promotion workflow.
- The six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.

## Regression coverage

- Existing candidates return their paginated review history, including the explicit decision.
- Unknown candidates return 404 without querying the review repository.
- Legacy unknown decisions remain representable as null.

## Verification

GitHub Actions run [48284310946](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48284310946) completed successfully.

- Fresh PostgreSQL 17 migration chain through revision 0043: passed.
- Requirement review decision constraints and append-only migration integration tests: passed.
- Nigerian source registry, evaluation, and read-only API smoke checks: passed.
- Ruff: passed.
- Mypy: passed.
- Pytest: **419 passed, 1 skipped, 31 warnings**.

## Result

The requirement-candidate review process is now inspectable through the API. New review decisions are preserved in immutable history, while older records are honestly represented as unknown rather than assigned invented outcomes.
