# Pass 176 — paginated read-only source catalogue

**Status:** Verified in GitHub Actions  
**Date:** 2026-11-30  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46416317008

## Objective

Allow read-only clients to discover registered regulatory sources without already knowing a source identifier.

## Implementation

- Added `SqlAlchemySourceRepository.list_all(limit, offset)`.
- The source query applies SQL-level limit and offset after deterministic ordering by source ID.
- Added `GET /api/v1/sources?limit=100&offset=0` in `apps/api/sources.py`.
- The response exposes source identity, name, organization, source type, jurisdiction, official URL, status, and authority endpoint reference.
- The route uses the existing read-only source repository and does not change source records.
- Added unit coverage for limit/offset handling and source status serialization.
- Added a PostgreSQL-backed CI smoke request for `GET /api/v1/sources?limit=1&offset=0`.
- Added the new API module and test to Ruff and mypy gates.

## Verification

GitHub Actions run [46416317008](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46416317008) completed successfully.

- Fresh PostgreSQL 17 database: all 39 Alembic revisions applied.
- Development seed scripts: ran twice with expected record counts and no duplicates.
- Seven read-only API smoke requests passed, including the source catalogue and requirement catalogue.
- Ruff: passed.
- Mypy: no issues in 12 gated source files.
- Pytest: **328 passed, 1 skipped, 31 warnings**.

## Limitations and security

- Source catalogue entries in the development fixture are fictional.
- Listing a source does not verify its authority or validate its legal status.
- Source acquisition, source creation, document creation, and provision creation remain behind the existing fail-closed mutation policy.
- All six legacy mutation endpoints remain HTTP 503 pending verified Keycloak authentication and authorization.
- The web frontend remains unimplemented.

## Result

Read-only clients can now browse registered regulatory sources using bounded, database-level pagination and inspect individual source records through the existing detail endpoint.
