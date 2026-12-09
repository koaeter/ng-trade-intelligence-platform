# Pass 200 — Read-only provision-candidate catalogue API

**Status:** Verified in GitHub Actions  
**Date:** 2026-12-09  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48280405956

## Objective

Make extracted provision candidates visible to downstream review workflows and future user interfaces without enabling any mutation or bypassing Keycloak.

## Changes

Added a read-only API route:

`GET /api/v1/provision-candidates?document_id={document_id}&limit={limit}&offset={offset}`

The route:

- Requires a document ID and returns 404 when the document does not exist.
- Returns candidates in stable ID order with bounded pagination.
- Exposes candidate ID, document ID, artifact ID, extraction-segment ID, text, locator, candidate type, and lifecycle status.
- Uses the existing provision-candidate repository rather than duplicating query logic.
- Is registered in the main FastAPI application and included in Ruff/mypy CI checks.

The repository query contract now supports optional limit and offset while preserving the existing unpaginated call used by the review service.

## Governance boundaries

- This is a GET-only catalogue route.
- It does not accept, reject, classify, or publish candidates.
- Candidate type remains `UNCLASSIFIED` until a separate governed action.
- The existing review service remains application-layer only.
- All six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.

## Regression coverage

- Valid document lookup returns paginated candidate data and complete provenance references.
- Unknown documents return 404 without querying the candidate repository.
- Candidate status and classification are returned as explicit values.

## Verification

GitHub Actions run [48280405956](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48280405956) completed successfully.

- PostgreSQL migration chain through revision 0042: passed.
- Repeatable Nigerian registry seed and read-only API smoke tests: passed.
- Canonical revision-aware evaluation: passed.
- Ruff: passed.
- Mypy: passed with no issues in 26 source files.
- Pytest: **393 passed, 1 skipped, 31 warnings**.

## Result

The platform now exposes the candidate layer to read-only clients while keeping review decisions behind the existing human-governed application service and the still-disabled mutation boundary.
