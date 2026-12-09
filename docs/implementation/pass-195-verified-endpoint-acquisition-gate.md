# Pass 195 — Require verified authority endpoints before acquisition

**Status:** Verified in GitHub Actions  
**Date:** 2026-12-09  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48275939295

## Objective

Ensure an endpoint cannot be marked verified merely because an HTTP request returned, and prevent registered-source acquisition until the linked authority endpoint has passed verification.

## Changes

### 1. Strengthen endpoint verification

`VerifyAuthorityEndpoint` now requires:

- A response body within the configured maximum response size.
- An explicit HTTP status in the 2xx range.
- A retrieved URL exactly matching the registered endpoint URL.

404/5xx responses, redirects reported by custom fetchers, missing status, and oversized responses fail verification. The endpoint is updated to `FAILED` with a bounded diagnostic note when verification fails.

### 2. Gate registered-source acquisition

`RegisteredSourceAcquisitionService` now requires the linked authority endpoint repository and checks that the endpoint:

- Exists and is active.
- Has `VERIFIED` status.
- Has a URL exactly matching the source's registered official URL.

These checks happen before a fetcher is invoked. A rejected precondition therefore does not create an acquisition event or fetch external content.

### 3. Regression coverage

Added tests for:

- Successful exact-URL endpoint verification.
- 404 and redirect responses failing endpoint verification.
- Unverified endpoints being rejected without network access.
- Inactive and URL-mismatched endpoints being rejected.
- Successful registered-source acquisition after endpoint verification.

The acquisition and verification boundaries are now included in Ruff and mypy CI checks.

## Governance boundaries

- The initial seeded Nigerian endpoints remain `UNVERIFIED`; this pass does not verify them against live websites.
- No public endpoint-verification or acquisition mutation route is added.
- The six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.
- Successful endpoint verification establishes retrieval behaviour, not the legal authority or current legal effect of the content.
- Acquired content remains subject to artifact validation, extraction, provenance, and human review.

## Verification

GitHub Actions run [48275939295](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48275939295) completed successfully.

- PostgreSQL migration, seed, evaluation, and read-only API smoke checks: passed.
- Ruff: passed.
- Mypy: passed with no issues in 21 source files.
- Pytest: **380 passed, 1 skipped, 31 warnings**.

## Result

The registered-source acquisition path now depends on a verified, active, exact-URL authority endpoint. This is a necessary safety gate before building an operational source-acquisition workflow; it does not yet mean that the seeded Nigerian sources have been fetched.
