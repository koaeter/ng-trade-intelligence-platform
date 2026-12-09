# Pass 201 — Read-only provision-candidate review history

## Objective

Make human review decisions inspectable by read-only clients while preserving the existing review service as the only application path that can change candidate status or create an authoritative Provision.

## Changes

- Added a domain representation for a provision-candidate review event.
- Extended the review repository port with a paginated, candidate-scoped history query.
- Implemented stable database ordering by review timestamp and event ID.
- Added `GET /api/v1/provision-candidates/{candidate_id}/reviews`.
- The route verifies that the candidate exists, returns 404 for unknown candidates, and supports bounded pagination.
- Exposes the review event ID, candidate ID, reviewer reference, decision, reason, and timestamp.
- Added API tests for pagination, returned history, and unknown candidate handling.
- Included the new domain model in CI quality checks.

## Governance boundaries

- This is a GET-only route; it cannot create or modify review decisions.
- Review history remains append-only under the existing database integrity protections.
- Reviewer references and reasons are returned only through the candidate-scoped review-history route; they are not added to broad candidate listings.
- No mutation endpoint is enabled and all six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.
- This pass does not approve legal provisions, requirements, or compliance rules.

## Verification

GitHub Actions verification is pending for the commit containing this pass. The preceding Pass 200 run completed successfully with 393 passed tests, 1 skipped, and 31 warnings; that result does not include this pass.

## Result

Read-only clients can now inspect not only the current candidate status but also the sequence of human review events that produced it. This closes a visibility gap in the source-to-provision governance chain without weakening the mutation boundary.
