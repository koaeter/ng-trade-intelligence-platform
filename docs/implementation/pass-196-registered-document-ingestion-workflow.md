# Pass 196 — Registered document acquisition and artifact ingestion workflow

**Status:** Verified in GitHub Actions  
**Date:** 2026-12-09  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48276512373

## Objective

Connect the existing registered-source acquisition gate to the existing immutable source-artifact ingestion service through one application-layer workflow.

## Changes

Added `IngestRegisteredDocument` in `packages/application/source/registered_document_ingestion.py`.

The workflow:

1. Loads the registered source.
2. Loads the requested document.
3. Confirms the document belongs to that source before external acquisition.
4. Delegates retrieval to `RegisteredSourceAcquisitionService`, which requires an active, verified, exact-URL endpoint.
5. Passes the successful acquisition response and acquisition-event ID into `SourceIngestionService`.
6. Returns a result linking source, document, acquisition event, and persisted artifact.

The caller retains control of the database unit of work and transaction commit.

## Regression coverage

- Successful orchestration carries the acquisition event ID into artifact ingestion.
- A document belonging to another source is rejected before the fetcher is called.
- Missing source or document records are rejected before acquisition or storage.

## Boundaries

- This pass introduces no public mutation endpoint.
- It does not enable any of the six disabled legacy mutation routes.
- It does not run text extraction, OCR, provision candidate extraction, or human review.
- The original artifact remains the source evidence; no legal interpretation is produced.
- The workflow does not claim that any real Nigerian source has yet been fetched.

## Verification

GitHub Actions run [48276512373](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48276512373) completed successfully.

- Fresh PostgreSQL migration chain: passed.
- Repeatable development and Nigerian source registry seeds: passed.
- Canonical revision-aware evaluation: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed with no issues in 22 source files.
- Pytest: **383 passed, 1 skipped, 31 warnings**.

## Result

The platform now has a cohesive application workflow from a registered source/document pair through verified retrieval to raw artifact ingestion. The next natural dependency is to connect that artifact to persisted extraction runs, extracted text, and stable segments before creating reviewable provision candidates.
