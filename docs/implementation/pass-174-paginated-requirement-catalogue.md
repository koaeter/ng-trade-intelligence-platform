# Pass 174 — paginated read-only requirement catalogue

**Status:** Verified in GitHub Actions  
**Date:** 2026-11-30  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46415153271

## Objective

Allow read-only clients to discover requirements without already knowing a requirement identifier, while keeping the existing detail endpoint.

## Implementation

Added `GET /api/v1/requirements` to the requirements query router.

- `limit` defaults to 100 and is constrained to 1–500.
- `offset` defaults to 0 and cannot be negative.
- Results use the same structured response model as requirement detail.
- Repository ordering is deterministic by requirement identifier.
- The route is read-only and uses `SqlAlchemyRequirementRepository.list_all()`.

The list and detail routes share a serializer so scope and evidence fields remain consistent.

## Verification

GitHub Actions run [46415153271](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46415153271) completed successfully.

- Fresh PostgreSQL 17 migrations: all 39 revisions applied.
- Development seed scripts: repeatability and expected record counts verified.
- API smoke tests: six GET requests passed, covering sources, documents, provisions, evidence, requirement detail, and requirement listing.
- Ruff gated checks: passed.
- Mypy gated checks: no issues in 10 source files.
- Pytest: **327 passed, 1 skipped, 31 warnings**.
- New unit coverage verifies requirement list pagination and the detail endpoint's structured scope/evidence output and 404 behaviour.

## Limitations

- This endpoint lists the current requirement records; it does not publish, validate, activate, or otherwise change rule sets.
- The development requirement is fictional and non-authoritative.
- The six legacy mutation endpoints remain disabled pending live Keycloak authentication and authorization verification.
- The web frontend remains unimplemented.

## Result

A read-only client can now browse the requirement catalogue with bounded pagination and retrieve an individual requirement with structured product, HS-code, country, market, and evidence scope.
