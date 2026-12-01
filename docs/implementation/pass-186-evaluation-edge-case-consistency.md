# Pass 186 — evaluation edge-case consistency

## Objective

Check that revision-aware evaluation produces consistent, conservative results across temporal boundaries, scope, facts, evidence, and immutable rule-set membership.

## Findings and corrections

### 1. Effective-period boundary

The canonical temporal value object uses a half-open period: the start date is inclusive and the end date is exclusive. The Requirement domain model previously used an inclusive end date, which could make evaluation disagree depending on which domain path was called.

Requirement.is_effective_on() now follows the same interval convention: [effective_from, effective_to). A requirement is active on its start date and the day before its end date, but inactive on its end date. A missing end date remains open-ended.

### 2. Missing referenced evidence

The revision-aware service resolves evidence IDs from the immutable requirement revision. Previously, missing evidence records were filtered out before evaluation. If one evidence record was missing but another was present and verified, the remaining evidence could incorrectly support an APPLICABLE result.

The deterministic evaluator now compares the resolved evidence count with the revision's declared evidence references. If any referenced record is missing, the evidence result and final result are UNRESOLVED. This is distinct from a requirement that declares no evidence at all, which remains INSUFFICIENT_EVIDENCE, and from present but unverified evidence, which remains UNRESOLVED.

The correction is deliberately conservative: missing data is not treated as proof that a requirement is satisfied or that evidence is simply unnecessary.

## Regression coverage

- Requirement effective-period start remains inclusive.
- Requirement effective-period end is exclusive.
- A missing evidence record referenced by an immutable requirement revision yields UNRESOLVED, not INSUFFICIENT_EVIDENCE or APPLICABLE.
- The trace's evidence result records the unresolved evidence state.
- Existing tests continue to cover active rule-set membership, revision identity checks, expired requirements, evidence verification, and trace provenance.

The changed evaluator and regression tests are included in the CI Ruff gate. The complete pytest suite and PostgreSQL-backed evaluation harness run as part of the same workflow.

## Security and authority boundaries

No public mutation route is enabled or added. All six previously disabled data-mutation endpoints remain fail-closed pending verified Keycloak authentication and per-operation authorization.

These tests exercise deterministic application behaviour only. The development cocoa fixture is fictional and non-authoritative; passing evaluation tests do not establish Nigerian legal requirements or constitute export compliance advice.

## Verification

GitHub Actions run [46643869134](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46643869134) completed successfully.

- Fresh PostgreSQL 17 migration chain: all 40 revisions applied.
- Repeatable development seeds: passed.
- Canonical revision-aware PostgreSQL evaluation and trace provenance: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed.
- Pytest: **347 passed, 1 skipped, 31 warnings**.
