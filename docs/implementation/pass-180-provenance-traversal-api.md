# Pass 180 — document/provision/evidence provenance traversal

**Status:** Verified in GitHub Actions  
**Date:** 2026-11-30  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46417860740

## Objective

Make the read-only source catalogue navigable through its provenance hierarchy, rather than requiring clients to fetch global lists and filter them themselves.

## Implementation

### Repository queries

- Added `SqlAlchemyProvisionRepository.list_for_document(document_id, limit, offset)`.
- Added `SqlAlchemyEvidenceRepository.list_for_provision(provision_id, limit, offset)`.
- Both queries apply deterministic ordering and database-level pagination.

### API routes

- Added `GET /api/v1/documents/{document_id}/provisions`.
  - Confirms the document exists; otherwise returns HTTP 404.
  - Returns that document's provision records.
- Added `GET /api/v1/provisions/{provision_id}/evidence`.
  - Confirms the provision exists; otherwise returns HTTP 404.
  - Returns evidence linked to that provision.

Both routes use the same response structures as the existing provision and evidence catalogues.

### Tests

- Added unit tests for document-to-provisions lookup and pagination.
- Added unit tests for provision-to-evidence lookup and pagination.
- Added PostgreSQL-backed API smoke checks for both relationship routes.

## Verification

GitHub Actions run [46417860740](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46417860740) completed successfully.

- Fresh PostgreSQL 17 database: all 39 migrations applied.
- Development seeds: both scripts ran twice and expected row counts were verified.
- Twelve read-only API smoke requests passed, including both new provenance traversal routes.
- Ruff: passed.
- Mypy: no issues in 15 gated source files.
- Pytest: **333 passed, 1 skipped, 31 warnings**.

## Limitations and security

- These routes expose stored relationships; they do not determine legal authority, amendment, repeal, applicability, or export compliance.
- The development fixture remains fictional and non-authoritative.
- The routes are read-only.
- All six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.
- The web frontend remains unimplemented.

## Result

A client can now navigate the development source chain through source, document, provision, and evidence catalogues, including document-specific provisions and provision-specific evidence.
