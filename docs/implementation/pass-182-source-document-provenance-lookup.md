# Pass 182 — source-to-document provenance lookup

**Status:** Verified in GitHub Actions  
**Date:** 2026-11-30  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46418713830

## Objective

Allow clients to navigate from a registered source directly to its documents without loading the global document catalogue.

## Implementation

- Added `SqlAlchemyDocumentRepository.list_for_source(source_id, limit, offset)`.
- Added `GET /api/v1/sources/{source_id}/documents`.
- The route verifies the source exists and returns HTTP 404 if it does not.
- The query applies deterministic ordering and database-level pagination.
- The response reuses the document catalogue schema.
- Added unit coverage for source existence, pagination arguments, and document/source linkage.
- Added a PostgreSQL-backed CI smoke request for the seeded source and its document.

## Verification

GitHub Actions run [46418713830](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46418713830) completed successfully.

- Fresh PostgreSQL 17 database: all 39 migrations applied.
- Development seeds: both scripts ran twice and expected row counts were verified.
- Thirteen read-only API smoke requests passed, including source-to-document navigation.
- Ruff: passed.
- Mypy: no issues in 15 gated source files.
- Pytest: **335 passed, 1 skipped, 31 warnings**.

## Result

The source provenance chain can now be browsed from a source to its documents, from a document to its provisions, and from a provision to its supporting evidence. All routes are read-only and paginate at the database layer.
