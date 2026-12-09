# Pass 193 — Align Nigerian source registrations with authority endpoints

**Status:** Verified in GitHub Actions  
**Date:** 2026-12-09  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48274523910

## Objective

Ensure every initial Nigerian source registration references an authority endpoint with the exact same registered URL.

## Finding

Several initial source records pointed to a specific official document or page while their linked endpoint pointed only to the authority homepage. The source acquisition service requires a registered source and its endpoint link; the registration application service also requires the source URL to match the selected endpoint URL.

That mismatch meant some seeded source records could not be registered through the same controlled workflow used by the application.

## Changes

- Added exact authority endpoints for SON product-certification guidance.
- Added exact endpoints for both NAFDAC export guideline PDFs.
- Corrected the NAQS export-requirements endpoint to its page URL and added a dedicated plant-quarantine endpoint.
- Added the exact NCS export-procedure endpoint.
- Updated each affected source record to reference its matching endpoint.
- Added a regression test requiring every initial source to reference an existing endpoint and match its URL exactly.

## Boundaries

- The endpoints are still unverified.
- The sources remain discovery records.
- This pass does not fetch or validate remote content.
- It does not establish legal authority, approve a document, or publish a requirement.
- No mutation API is enabled.

## Verification

GitHub Actions run [48274523910](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48274523910) completed successfully.

- PostgreSQL migration, seed, evaluation, and read-only API smoke checks: passed.
- Ruff: passed.
- Mypy: passed.
- Pytest: **371 passed, 1 skipped, 31 warnings**.

## Result

The initial Nigerian source corpus now has a consistent endpoint-to-source URL relationship. This removes a registration/acquisition configuration defect but does not yet mean the documents have been acquired or reviewed.
