# Pass 181 — read-only requirement candidate search

**Status:** Verified in GitHub Actions  
**Date:** 2026-11-30  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46418339006

## Objective

Provide a read-only discovery endpoint that narrows the requirement catalogue using an export scenario's product, HS classification, origin, destination, and effective date.

## API

`GET /api/v1/requirements/candidates`

Supported optional filters:

- `product_id`
- `hs_version_id`
- `hs_code`
- `origin_country_code`
- `destination_market_code`
- `effective_on`
- `limit` (1–500, default 100)
- `offset` (non-negative, default 0)

All supplied filters are combined. The repository applies filters and pagination in SQL using correlated existence checks, then bulk-loads requirement scope and evidence records.

## Candidate semantics

This endpoint is a discovery filter, not an applicability or compliance determination.

- If a requirement has entries for a supplied scope dimension, at least one entry must match that filter.
- If a requirement has no entries for a dimension, that dimension is treated as unconstrained for candidate discovery.
- If `effective_on` is supplied, the requirement must be effective on that date.
- A candidate with incomplete scope may still be returned. The response retains its scope fields and `scope_is_general` flag so downstream evaluation can distinguish a general rule from incomplete scope.
- The endpoint does not evaluate evidence sufficiency, rule trees, legal authority, or final compliance.

## Implementation

- Refactored requirement row mapping into a shared bulk mapper.
- Added SQL-level candidate filtering for product, HS version/code, origin country, destination market, and effective date.
- Added `GET /api/v1/requirements/candidates` before the dynamic requirement-detail route.
- Added API unit coverage for filter parameter handling.
- Added PostgreSQL-backed positive and negative smoke checks:
  - Matching cocoa / HS2022 1801 / NG / DE / 2026-11-30 returns the fictional development requirement.
  - A mismatched HS code 0901 excludes that requirement.
- Existing requirement list/detail and pagination behaviour remains available.

## Verification

GitHub Actions run [46418339006](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46418339006) completed successfully.

- Fresh PostgreSQL 17 migrations: all 39 revisions applied.
- Development seed scripts: both ran twice and expected record counts were verified.
- Candidate search: positive and negative PostgreSQL-backed API checks passed.
- All read-only source/document/provision/evidence/requirement smoke checks passed.
- Ruff: passed.
- Mypy: no issues in 15 gated source files.
- Pytest: **334 passed, 1 skipped, 31 warnings**.

## Security and limitations

- The fixture requirement is fictional and non-authoritative.
- Candidate search must not be presented as a final export-compliance answer.
- No mutation route was enabled.
- All six legacy mutation endpoints remain HTTP 503 pending verified Keycloak authentication and authorization.
- The web frontend remains unimplemented.

## Result

The API can now narrow the requirement catalogue for a proposed export scenario without making a legal or compliance conclusion. This is a query-stage building block for the later rule-set-backed evaluation workflow.
