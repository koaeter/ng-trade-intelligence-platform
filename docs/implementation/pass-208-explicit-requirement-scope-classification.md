# Pass 208 — Explicit general versus incomplete requirement scope

## Objective

Prevent an empty requirement scope from being interpreted as general applicability. A requirement must either declare at least one specific applicability dimension or be explicitly classified as generally applicable.

## Scope classification

The canonical scope candidate now carries `scope_is_general`.

- **Specific:** at least one product, HS-code, origin-country, or destination-market dimension is supplied. The scope cannot simultaneously be marked general.
- **General:** `scope_is_general=true` is an explicit declaration. Specific applicability dimensions must be empty.
- **Incomplete / unspecified:** no applicability dimensions are supplied and `scope_is_general=false`. This state is not eligible for REVIEWED and must not be promoted.

Effective dates and conditions remain independent constraints; they do not by themselves turn an otherwise empty applicability scope into a general scope.

## Changes

- Scope normalization requires either specific applicability dimensions or an explicit general declaration.
- Scope attachment accepts and persists the explicit classification.
- Existing legacy scope rows migrate to `scope_is_general=false`; empty legacy scopes therefore remain incomplete rather than being silently broadened.
- Human review blocks incomplete scopes. REVIEWED requires explicit scope-review confirmation and a complete specific or general classification.
- A rejected candidate may be reviewed without a scope; if a reviewer claims to have reviewed scope, a scope proposal must exist.
- Review events snapshot the scope classification so the reviewed decision remains auditable even if the proposal is later changed through a separately governed workflow.
- Read-only scope and review-history APIs expose the classification.
- Deterministic requirement matching returns true for explicitly general requirements, while an empty unclassified scope remains unresolved.

## Database

Migration `0044` adds a non-null general-scope flag to scope candidates with a safe false default, and a nullable scope-classification snapshot to review events. Existing review events retain NULL because their historical scope classification cannot be reconstructed.

## Governance boundaries

- General applicability must be explicitly declared; it is never inferred from missing restrictions.
- This pass does not create or promote an authoritative Requirement.
- It does not activate a rule-set or make a legal interpretation.
- The six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.

## Regression coverage

Tests cover specific scopes, explicit general scopes, conflicting classifications, empty/unclassified scopes, human-review requirements, review-history snapshots, read API responses, and the PostgreSQL migration.

## Verification

GitHub Actions run [48289862098](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48289862098) completed successfully.

- Fresh PostgreSQL 17 migration chain through revision 0044: passed.
- Existing Nigerian source registry and development seed checks: passed.
- Canonical revision-aware evaluation and read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed.
- Pytest: **427 passed, 1 skipped, 31 warnings**.

## Result

The platform now distinguishes genuinely general requirements from incomplete scope data. This closes an important false-positive path before authoritative requirement promotion is implemented.
