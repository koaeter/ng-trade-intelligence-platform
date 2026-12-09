# Pass 204 — Attach structured scope to requirement candidates

## Objective

Connect the existing scope-normalization logic and persistence repository through an application workflow, while keeping proposed scope separate from reviewed or authoritative applicability rules.

## Changes

Added `AttachRequirementScopeToCandidate`.

The workflow:

1. Loads the requirement candidate and rejects unknown IDs.
2. Normalizes proposed product, HS-code, origin-country, destination-market, date, and condition values through the existing scope service.
3. Returns an identical existing scope proposal on repeat execution.
4. Rejects conflicting existing scope data rather than silently replacing it.
5. Rejects creation of new scope data for terminal ACCEPTED or REJECTED candidates.
6. Persists the normalized scope proposal without changing candidate status.

## Governance boundaries

- Scope data remains a proposal attached to a RequirementCandidate.
- Attaching scope does not mark the candidate reviewed or accepted.
- It does not create an authoritative Requirement or immutable revision.
- It does not infer scope from AI or from unverified source material.
- It does not alter rule-set membership or activation.
- No public mutation endpoint is added; the six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.

## Regression coverage

- Structured values are normalized and persisted.
- Repeat execution is idempotent.
- Conflicting existing scope is rejected without overwrite.
- Missing candidates are rejected.
- Terminal candidates cannot receive new scope proposals.

## Verification

GitHub Actions run [48282632964](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48282632964) completed successfully.

- Fresh PostgreSQL 17 migration chain through revision 0042: passed.
- Nigerian source registry and development seed checks: passed.
- Canonical revision-aware evaluation harness: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed with no issues in 26 source files.
- Pytest: **407 passed, 1 skipped, 31 warnings**.

## Result

The requirement-authoring domain now has a clear, testable path for attaching structured scope proposals to extracted requirement candidates. The candidate remains unapproved until a separate human review and governed authoring process is implemented.
