# Pass 206 — Governed preliminary requirement-candidate review

## Objective

Implement the human review transition for requirement candidates while reserving ACCEPTED status for a later operation that creates an authoritative Requirement.

## Changes

Added `ReviewRequirementCandidate` and `RequirementCandidateReviewDecision`.

The service:

- Requires an existing candidate in EXTRACTED or REVIEWED status.
- Requires a non-empty reviewer reference.
- Supports preliminary REVIEWED and REJECTED decisions only.
- Requires an attached scope proposal and explicit `scope_reviewed=true` before marking a candidate REVIEWED.
- Allows rejection without a scope proposal and records whether scope was reviewed.
- Appends a review-history record before updating candidate status.
- Returns the updated candidate state.

The requirement-candidate repository now supports a typed status transition operation.

## Deliberate acceptance boundary

The service does not accept a candidate. ACCEPTED is reserved for a separate promotion workflow that must create and persist the authoritative Requirement, resolve its structured scope against canonical product/HS-code/country/market records, and preserve source evidence. This avoids an ACCEPTED candidate state that has no corresponding Requirement.

## Governance boundaries

- Review decisions are human-supplied application inputs.
- A scope proposal is not treated as reviewed merely because it exists.
- REVIEWED is not the same as ACCEPTED.
- No authoritative Requirement or rule-set revision is created in this pass.
- No public mutation API is added; the six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.

## Regression coverage

- Successful review records reviewer reference, scope-review flag, timestamp, and candidate status.
- REVIEWED requires an existing scope proposal and explicit scope-review confirmation.
- REJECTED can be recorded without scope.
- ACCEPTED is rejected by this preliminary review service.
- Terminal candidates and blank reviewer references are rejected.

## Verification

GitHub Actions verification is pending for this pass.

## Result

The requirement-candidate lifecycle now has an explicit preliminary human-review stage. The platform preserves the distinction between extracted, reviewed, rejected, and ultimately accepted requirements; acceptance cannot be recorded without a later authoritative promotion step.
