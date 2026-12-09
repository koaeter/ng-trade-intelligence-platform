# Pass 203 — Read-only requirement-candidate catalogue

## Objective

Expose persisted requirement candidates to read-only clients so the next stage of the regulatory knowledge workflow can inspect proposed obligations without creating or activating authoritative requirements.

## Changes

Added:

`GET /api/v1/requirement-candidates?provision_id={provision_id}&limit={limit}&offset={offset}`

The endpoint:

- Requires an existing Provision and returns 404 when it does not exist.
- Uses the existing requirement-candidate repository.
- Returns candidate ID, originating provision ID, document ID, proposed name, normalized text, and candidate status.
- Uses stable ID ordering and bounded pagination.
- Does not expose a write action or alter candidate state.

The repository query port and SQLAlchemy implementation now support bounded pagination. The new router is registered in the FastAPI application and included in CI lint/type-check coverage.

## Governance boundaries

- The catalogue only exposes persisted candidate records.
- Candidate status remains explicit; EXTRACTED is not equivalent to reviewed or accepted.
- No scope is inferred, reviewed, or approved by this endpoint.
- No authoritative Requirement, immutable revision, rule-set membership, or active rule is created.
- No mutation route is added. All six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.

## Regression coverage

- Existing provision lookup is required before querying candidates.
- Unknown provisions return 404 without querying the candidate repository.
- Valid requests preserve candidate and source-provision provenance and pagination.

## Verification

GitHub Actions run [48282306410](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48282306410) completed successfully.

- Fresh PostgreSQL 17 migration chain through revision 0042: passed.
- Nigerian source registry and development seed checks: passed.
- Canonical revision-aware evaluation harness: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed with no issues in 26 source files.
- Pytest: **402 passed, 1 skipped, 31 warnings**.

## Result

Read-only clients can now follow the source-to-provision-to-requirement-candidate path. This provides a clearer bridge between the source ingestion workflow and the later requirement authoring/review workflow, without crossing the authority boundary.
