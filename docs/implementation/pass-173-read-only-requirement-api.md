# Pass 173 — read-only requirement detail API

**Status:** Verified in GitHub Actions  
**Date:** 2026-11-30  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46414851890

## Objective

Expose structured, evidence-linked requirement data through a read-only API route so a client can inspect a requirement without using a mutation endpoint.

## Implementation

Added `GET /api/v1/requirements/{requirement_id}` in `apps/api/requirements.py`.

The response includes:

- Requirement identity, name, and effective dates
- Product scope
- HS version/code scope
- Origin-country scope
- Destination-market scope
- Evidence identifiers
- The explicit general-scope flag

Scope collections are returned in stable sorted order. A missing requirement returns HTTP 404. The route only reads through `SqlAlchemyRequirementRepository`; it does not create or modify domain data.

The new router is registered by the FastAPI application. The CI PostgreSQL smoke test now exercises the seeded fictional requirement through this endpoint.

## Tests and verification

Workflow [46414851890](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46414851890) completed successfully:

- Fresh PostgreSQL migration chain: all 39 revisions applied.
- Repeatable seed scripts: passed with expected counts.
- Read-only API smoke tests: five endpoints passed, including the new requirement detail route.
- Ruff gated checks: passed.
- Mypy gated checks: no issues in 10 source files.
- Pytest: **326 passed, 1 skipped, 31 warnings**.

The new unit tests verify structured scope serialization, deterministic ordering, evidence IDs, and 404 handling.

## Security and scope

- This is a read-only route.
- It does not alter the six-endpoint fail-closed mutation policy.
- The six legacy mutation endpoints remain HTTP 503 pending verified Keycloak authentication and authorization.
- The returned requirement is development fixture data, not authoritative Nigerian export guidance.
- No frontend or live Keycloak integration is claimed.

## Result

A read-only API client can now retrieve a complete structured requirement record, including its product/HS/jurisdiction scope and evidence references, from PostgreSQL.
