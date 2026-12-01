# Pass 188 — immutable provision review history

## Objective

Protect human review decisions at the database boundary, not only in application code. A review event is an audit record and must not be silently rewritten or deleted.

## Changes

### 1. Database decision constraints

The provision_candidate_reviews table now enforces that decision is one of REVIEWED, ACCEPTED, or REJECTED. Reviewer references must contain at least one non-whitespace character.

The SQLAlchemy model declares the same check constraints so metadata-based test databases and the migrated PostgreSQL schema share the same invariants.

### 2. Append-only review history

Migration 0041 adds PostgreSQL triggers that reject UPDATE, DELETE, and TRUNCATE operations against provision_candidate_reviews. Because candidate deletion cascades to its review rows, the append-only trigger also prevents deleting a candidate once review history exists.

The migration is additive and follows revision 0040. Its downgrade removes the triggers, function, and check constraints.

### 3. Regression coverage

A PostgreSQL integration test creates an isolated schema, applies migration 0041, and verifies:

- A valid review decision can be inserted.
- An unsupported decision is rejected.
- A blank reviewer reference is rejected.
- Review UPDATE, DELETE, and TRUNCATE operations are rejected.
- Deleting a candidate with review history is rejected through the cascading foreign-key path.
- The original review record remains present after all rejected operations.

## Security and authority boundaries

The immutable record preserves what the application recorded; it does not authenticate the reviewer. Any future review API must bind reviewer_reference to the verified Keycloak subject and enforce the appropriate review permission. No review mutation API is introduced in this pass.

## Verification

GitHub Actions run [46645188506](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46645188506) completed successfully.

- Fresh PostgreSQL 17 migration chain: all 41 revisions applied.
- Repeatable development seeds: passed.
- Canonical revision-aware PostgreSQL evaluation and trace provenance: passed.
- Read-only API smoke tests: passed.
- PostgreSQL review-history constraints and append-only triggers: passed.
- Ruff: passed.
- Mypy: passed.
- Pytest: **349 passed, 1 skipped, 31 warnings**.
