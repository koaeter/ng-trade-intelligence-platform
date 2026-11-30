# Pass 178 — paginated read-only provision catalogue

**Status:** Verified in GitHub Actions  
**Date:** 2026-11-30  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46416892738

## Objective

Allow read-only clients to browse the provision-level text extracted from registered documents, with bounded database pagination.

## Implementation

- Added `SqlAlchemyProvisionRepository.list_all(limit, offset)`.
- The query orders by provision ID and applies SQL-level limit and offset.
- Added `GET /api/v1/provisions?limit=100&offset=0` in `apps/api/provisions.py`.
- The response includes provision ID, document ID, locator, text, and provision type.
- Registered the router alongside the existing provision detail route.
- Added unit coverage for pagination and provision response fields.
- Added a PostgreSQL-backed CI smoke request for `GET /api/v1/provisions?limit=1&offset=0`.
- Added the API module and tests to Ruff and mypy gates.

## Verification

GitHub Actions run [46416892738](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46416892738) completed successfully.

- All 39 migrations applied to a fresh PostgreSQL 17 database.
- Development seeds ran twice and produced the expected non-duplicated records.
- Nine read-only API smoke requests passed across source, document, provision, evidence, and requirement endpoints.
- Ruff: passed.
- Mypy: no issues in 14 gated source files.
- Pytest: **330 passed, 1 skipped, 31 warnings**.

## Limitations and security

- Provision text in the fixture is fictional and non-authoritative.
- Extracted provision text is evidence material; it is not itself a legal conclusion about applicability, amendment, repeal, or compliance.
- The route is read-only.
- All six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.
- The web frontend remains unimplemented.

## Result

The source-document read path now extends through to a paginated provision catalogue, allowing clients to browse the structured text records without mutation access.
