# Pass 171 — Local backend demo readiness

## Changes

- Replaced the obsolete `SessionLocal` imports in both development seed scripts with the current `SessionFactory`.
- Added tests for master-data idempotence, fixture prerequisites, and the fictional regulatory fixture records.
- Added a Windows PowerShell local backend guide covering Python setup, PostgreSQL startup, migrations, seed data, API startup, and tests.
- Updated the top-level README to reflect the implemented backend and its current security and frontend limitations.
- Added CI coverage for the complete Alembic migration chain against a newly created PostgreSQL database.

## Verification

GitHub Actions run [46403167925](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46403167925) completed successfully.

- All 39 migration revisions, from `0001_initial_persistence` through `0039`, applied to a fresh PostgreSQL 17 database.
- Ruff lint passed for the gated security, lifecycle, and development-script files.
- Mypy passed for the gated security and lifecycle boundary.
- Test suite: 324 passed, 1 skipped, 31 warnings.

The skipped test is the opt-in live Keycloak integration test; no Keycloak issuer or test-user credentials have been configured. The PostgreSQL migration run is separate from the test database, so the migration chain is validated without relying on `Base.metadata.create_all()`.

## Remaining boundary

This establishes a repeatable backend setup path, not a complete user-facing compliance workflow.

- The local setup has not yet been executed on the user's Windows machine.
- The web frontend remains unimplemented.
- All six legacy mutation endpoints remain disabled with HTTP 503.
- Live Keycloak token verification, positive and negative permission checks, and the separately reviewed authorization gate remain outstanding.
- The cocoa fixture is fictional, non-authoritative development data.
