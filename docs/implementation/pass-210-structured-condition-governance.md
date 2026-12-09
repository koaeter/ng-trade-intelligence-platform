# Pass 210 — Structured requirement-condition governance

## Objective

Connect extracted structured condition proposals to deterministic requirement rule authoring without assigning legal meaning or Boolean composition automatically.

## Changes

- Added a read-only `GET /api/v1/requirement-candidates/{candidate_id}/conditions` catalogue endpoint.
- Added `AuthorCandidateConditionTree`, an application service that requires a reviewed candidate and existing structured proposals.
- The supplied rule tree must reference the same candidate and contain every stored proposal exactly once. Missing, duplicated, foreign, or invented leaves are rejected.
- Empty groups and malformed NOT groups are rejected; NOT must have exactly one child.
- The author must supply the actual AND/OR/NOT tree. The service does not infer grouping from extraction order or treat a list of proposals as an implicit conjunction.
- Existing rule-set membership and immutable revision checks remain enforced by `RequirementRuleAuthoringService`.

## Boundaries

This pass does not publish requirements, create public mutation routes, or enable any of the six disabled legacy mutation endpoints. Structured proposals remain non-authoritative until an authorized reviewer authors a rule tree for a specific requirement revision and rule-set membership.

## Validation

The new unit tests cover review-state gating, exact leaf-set matching, candidate isolation, and explicit Boolean structure. The API tests cover read-only retrieval and missing-candidate handling. CI is the verification authority for the full PostgreSQL migration chain, lint, type checking, and test suite.
