# Pass 212 — Explicit review of requirement conditions

## Objective

Ensure structured requirement-condition proposals are reviewed deliberately before a candidate can be marked REVIEWED or promoted into an authoritative Requirement.

## Changes

- Added `conditions_reviewed` to immutable requirement-candidate review history.
- Added migration 0045. Existing review rows receive `false`, preserving uncertainty rather than assuming legacy condition review occurred.
- A REVIEWED decision now requires the reviewer to affirm that the candidate's conditions have been reviewed, including an explicit confirmation that no condition proposals apply.
- Requirement publication checks the latest review event and refuses promotion unless condition review is recorded alongside the existing scope review and scope-classification checks.
- Exposed condition-review state through the read-only review-history API.
- Added PostgreSQL migration coverage and unit/API regression tests.

## Governance boundaries

The flag records that a human reviewed the condition proposals; it does not approve extracted legal meaning, infer AND/OR/NOT composition, or create rule nodes. Rule-tree authoring remains a separate explicit action. Existing historical review events are not upgraded to approved condition reviews.

No public mutation route was added, and the six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.

## Validation

CI verifies the full PostgreSQL migration chain, repeatable seeds, canonical evaluation, read-only API smoke tests, lint, type checking, and the complete test suite.

## Validation result

CI run [48301481385](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48301481385) passed on PostgreSQL 17. It verified the full migration chain through revision 0045, repeatable seed counts (11 sources, 11 documents, 16 endpoints), canonical revision-aware evaluation, read-only API smoke tests, Ruff, mypy, and the complete test suite: **447 passed, 1 skipped**.
