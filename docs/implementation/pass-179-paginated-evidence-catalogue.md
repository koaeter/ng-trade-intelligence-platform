# Pass 179 — paginated read-only evidence catalogue

**Status:** Verified in GitHub Actions  
**Date:** 2026-11-30  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46417217150

## Objective

Expose supporting evidence records through a read-only catalogue so clients can inspect the provenance references associated with sources, documents, and provisions.

## Implementation

- Added `SqlAlchemyEvidenceRepository.list_all(limit, offset)`.
- The query orders by evidence ID and applies SQL-level pagination.
- Added `GET /api/v1/evidence?limit=100&offset=0` in `apps/api/evidence.py`.
- The response includes evidence ID, type, source ID, locator, excerpt, verification flag, document ID, and provision ID.
- Registered the route alongside the existing evidence detail endpoint.
- Added unit coverage for pagination, verification status, and provision linkage.
- Added a PostgreSQL-backed CI smoke request for `GET /api/v1/evidence?limit=1&offset=0`.
- Added the new API module and test to Ruff and mypy gates.

## Verification

GitHub Actions run [46417217150](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46417217150) completed successfully.

- All 39 Alembic revisions applied to a fresh PostgreSQL 17 database.
- Development seed scripts ran twice with expected record counts and no duplicates.
- Ten read-only API smoke requests passed across source, document, provision, evidence, and requirement catalogues and detail routes.
- Ruff: passed.
- Mypy: no issues in 15 gated source files.
- Pytest: **331 passed, 1 skipped, 31 warnings**.

## Limitations and security

- Evidence records are supporting material and provenance references, not independent legal determinations.
- The seeded evidence is fictional and non-authoritative.
- This endpoint is read-only.
- All six legacy mutation endpoints remain HTTP 503 pending verified Keycloak authentication and authorization.
- The web frontend remains unimplemented.

## Result

The read-only catalogue now covers the source-to-document-to-provision-to-evidence chain, with bounded database pagination and structured detail retrieval.
