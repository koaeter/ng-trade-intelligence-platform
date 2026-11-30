# Pass 177 — paginated read-only document catalogue

**Status:** Verified in GitHub Actions  
**Date:** 2026-11-30  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46416604685

## Objective

Allow read-only clients to browse registered regulatory documents without already knowing a document identifier.

## Implementation

- Added `SqlAlchemyDocumentRepository.list_all(limit, offset)`.
- The query applies SQL-level pagination after deterministic ordering by document ID.
- Added `GET /api/v1/documents?limit=100&offset=0` in `apps/api/documents.py`.
- The response includes document ID, source ID, title, document type, publication date, effective dates, and version label.
- Registered the router alongside the existing document detail and provenance routes.
- Added unit coverage for limit/offset behaviour and document response serialization.
- Added a PostgreSQL-backed CI smoke request for `GET /api/v1/documents?limit=1&offset=0`.
- Added the module and tests to Ruff and mypy gates.

## Verification

GitHub Actions run [46416604685](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46416604685) completed successfully.

- Fresh PostgreSQL 17 database: all 39 Alembic revisions applied.
- Development seed scripts: both ran twice; expected record counts verified without duplicates.
- Eight read-only API smoke requests passed, including source, document, and requirement catalogues.
- Ruff: passed.
- Mypy: no issues in 13 gated source files.
- Pytest: **329 passed, 1 skipped, 31 warnings**.

## Limitations and security

- The fixture document is fictional and non-authoritative.
- Listing a document does not establish legal force, applicability, or current validity.
- Source/document creation and other data mutations remain disabled at the API boundary pending verified Keycloak authentication and authorization.
- All six legacy mutation endpoints remain HTTP 503.
- The web frontend remains unimplemented.

## Result

Read-only clients can browse source documents with bounded, database-level pagination and retrieve individual documents with the existing detail and provenance endpoints.
