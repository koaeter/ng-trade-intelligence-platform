# Pass 172 — PostgreSQL seed and read-only API verification

**Status:** Verified in GitHub Actions  
**Date:** 2026-11-30  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46414398200

## Objective

Move backend validation beyond isolated unit tests and schema creation by exercising the development seed scripts and read-only API against a real, freshly migrated PostgreSQL database.

## Work completed

1. Centralized SQLAlchemy model registration in `infrastructure/database/__init__.py`. The package now imports the mapped model modules so foreign-key targets defined in separate modules are present on shared metadata.
2. Corrected master-data seed ordering by flushing prerequisite country and HS-version records before dependent market and HS-code records.
3. Corrected requirement persistence ordering in `SqlAlchemyRequirementRepository.add`: flush the parent requirement before adding its manually managed association rows.
4. Added CI execution of both seed scripts twice against the fresh PostgreSQL database.
5. Added count assertions for the expected master data and fictional regulatory fixture.
6. Added FastAPI TestClient smoke checks for four GET endpoints:
   - `GET /api/v1/sources/development-regulatory-fixture`
   - `GET /api/v1/documents/development-export-guideline`
   - `GET /api/v1/provisions/DEV-4.2`
   - `GET /api/v1/evidence/evidence-dev-001`
7. Updated the root README to describe the verified CI milestone.

## Verification results

GitHub Actions run [46414398200](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46414398200) completed successfully.

- Fresh PostgreSQL 17 database: all 39 Alembic revisions applied.
- Repeatable seed scripts: both scripts ran twice successfully.
- Expected counts verified:
  - countries: 4
  - markets: 4
  - products: 1
  - HS versions: 1
  - HS codes: 1
  - sources, documents, provisions, evidence, requirements: 1 each
  - requirement-products, requirement-HS-codes, requirement-evidence associations: 1 each
- Read-only API smoke checks: all four GET endpoints returned HTTP 200 and the expected fixture content.
- Ruff: passed for the gated security, lifecycle, and development-script files.
- Mypy: no issues in 10 gated source files.
- Pytest: **324 passed, 1 skipped, 31 warnings**. The skip is the opt-in live Keycloak integration test; no live Keycloak issuer or test credentials are configured.

## Important limitations

- These checks run in GitHub-hosted CI; the application has not yet been launched on the user's Windows machine.
- The fixture is fictional, development-only, and non-authoritative.
- The web frontend is not implemented.
- Live Keycloak authentication and authorization have not yet been verified.
- All six legacy mutation endpoints remain fail-closed with HTTP 503. This pass does not authorize their re-enablement.
- No end-to-end export-compliance evaluation workflow is claimed.

## Result

The backend now has a verified CI path that migrates a fresh PostgreSQL database, loads repeatable development data, and retrieves that data through actual read-only FastAPI endpoints. The next milestone can build on this foundation without requiring local environment installation first.
