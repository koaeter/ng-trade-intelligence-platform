# Pass 202 — Persist requirement candidates from accepted provisions

## Objective

Connect the reviewed-provision layer to the requirement-authoring layer. An accepted Provision is the only input to this workflow; the result is a reviewable RequirementCandidate, not an authoritative Requirement.

## Changes

Added `CreateRequirementCandidateFromProvision` in the application layer.

The workflow:

1. Loads an existing Provision by ID.
2. Uses the existing pure requirement-candidate extractor to normalize its text and propose a concise name.
3. Checks for an existing candidate linked to that provision.
4. Returns an identical existing candidate on repeat execution, preserving its current review status.
5. Rejects conflicting existing candidate data instead of overwriting it.
6. Persists a new candidate only when none exists.

The service is deliberately scoped to one provision per execution. A future batch orchestration can call it for a bounded set of accepted provisions without changing the domain contract.

## Governance boundaries

- The input is an authoritative Provision, which is created only by the existing human review service.
- The output remains in the EXTRACTED candidate state.
- No applicability scope is inferred.
- No Requirement, immutable requirement revision, rule-set membership, or active rule is created.
- No public mutation route is introduced.
- The six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.
- AI is not involved in this deterministic transformation.

## Regression coverage

- Successful candidate creation retains provision/document provenance.
- Repeat execution returns the existing candidate without adding a duplicate.
- Existing review state is preserved.
- Conflicting candidate content is rejected.
- Missing provisions and blank provision text are rejected.

## Verification

GitHub Actions run [48281816864](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48281816864) completed successfully.

- Fresh PostgreSQL 17 migration chain through revision 0042: passed.
- Nigerian source registry and development seed checks: passed.
- Canonical revision-aware evaluation harness: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed with no issues in 26 source files.
- Pytest: **400 passed, 1 skipped, 31 warnings**.

## Result

The platform now has an explicit application-layer hand-off from human-accepted legal provisions to structured requirement candidates. This fills a domain integration gap while preserving the distinction between source-derived candidate material and approved compliance requirements.
