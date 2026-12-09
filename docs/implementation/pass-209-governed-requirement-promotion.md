# Pass 209 — Governed promotion of reviewed requirement candidates

## Objective

Harden the existing application-layer publication service so an extracted or merely scoped candidate cannot become an authoritative Requirement without a completed human review, a matching scope classification, and verified source evidence.

## Promotion gates

Publication now requires:

1. The candidate exists and is in REVIEWED status.
2. A scope proposal exists and the publication decision confirms scope review.
3. The latest append-only candidate review event is REVIEWED, explicitly records scope review, and has the same general/specific classification as the current scope proposal.
4. A specific scope contains at least one product, HS-code, origin-country, or destination-market dimension; or a general scope is explicitly declared in the scope proposal and reconfirmed in the publication decision.
5. Every catalog reference resolves to an existing product, HS code, country, or market.
6. At least one unique evidence reference is supplied; every evidence record exists, is verified, and is linked to the candidate's source document or provision.
7. The effective period is valid.

General applicability is copied from the reviewed scope proposal into the authoritative Requirement. It is not inferred from empty arrays or supplied independently of the review record.

## Conditions boundary

The current scope proposal stores free-text conditions, while authoritative Requirement conditions have a separate structured representation. Publication therefore fails closed when unstructured scope conditions are present rather than silently dropping them. Structured condition promotion remains a separate integration task.

## Review-history query

Added `get_latest_for_candidate` to the review repository contract and SQLAlchemy implementation. Publication verifies the latest event rather than accepting an old REVIEWED event when the candidate's current status or scope has changed.

## Governance boundaries

- The service does not add a public mutation endpoint.
- The six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.
- Publication does not publish or activate a rule-set. The authoritative Requirement still requires the existing revision and rule-set governance workflow before evaluation can use it.
- No AI-generated content is approved automatically.

## Regression coverage

Tests cover candidate status, latest review consistency, specific and general scope promotion, incomplete scope, general-scope confirmation, verified evidence, evidence provenance, duplicate evidence, and unsupported free-text conditions.

## Verification

GitHub Actions run [48290885131](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48290885131) completed successfully.

- Fresh PostgreSQL 17 migration chain through revision 0044: passed.
- Development seed repeatability and canonical revision-aware evaluation: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed.
- Pytest: **436 passed, 1 skipped, 31 warnings**.

## Result

The application-layer promotion boundary now prevents an unreviewed, incorrectly scoped, or unsupported candidate from becoming an authoritative Requirement. The service is deliberately not exposed through the API while mutation authorization remains disabled.
