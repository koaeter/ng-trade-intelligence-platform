# Pass 199 — Preserve accepted provision candidate provenance

**Status:** Verified in GitHub Actions  
**Date:** 2026-12-09  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48279441229

## Objective

Ensure that converting a reviewed provision candidate into an authoritative `Provision` does not sever its link to the original extraction evidence.

## Finding

The human-review service created a `Provision` from an accepted candidate's document, locator, and text, but the new provision did not retain the candidate ID. The review history and candidate still existed, but the provision catalogue did not provide a direct, durable reference back to that candidate.

## Changes

- Added nullable `candidate_id` to the Provision domain model and SQLAlchemy model.
- Added migration `0042` with a foreign key to `provision_candidates` and a unique constraint.
- Kept the field nullable so legacy provisions remain valid.
- Used `ON DELETE RESTRICT` so a candidate linked to an authoritative provision cannot be deleted.
- Updated `ProvisionReviewService` to set `candidate_id` when accepting a candidate.
- Updated the SQLAlchemy provision repository to persist and return the candidate ID.
- Exposed `candidate_id` in the read-only provision catalogue API.
- Added PostgreSQL integration coverage for legacy null values, valid candidate links, duplicate candidate links, missing candidate references, and deletion protection.
- Added a unit assertion that accepted provisions retain the originating candidate ID.

## Resulting provenance chain

`Source → Document → SourceArtifact → ExtractionRun → ExtractionSegment → ProvisionCandidate → Provision → ReviewHistory`

The candidate remains the extraction-stage record; the Provision is created only by the governed human-review service.

## Governance boundaries

- Existing provisions remain readable with `candidate_id = null`.
- A candidate can be linked to at most one provision.
- Candidate records referenced by provisions cannot be deleted.
- The migration does not auto-accept candidates or create provisions for existing candidate rows.
- No public mutation route is added and all six legacy mutation endpoints remain disabled.

## Verification

GitHub Actions run [48279441229](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48279441229) completed successfully.

- Fresh PostgreSQL migration chain through revision 0042: passed.
- Nigerian source registry seed and read-only API smoke checks: passed.
- Canonical revision-aware evaluation: passed.
- Provision provenance migration integration test: passed.
- Ruff: passed.
- Mypy: passed with no issues in 25 source files.
- Pytest: **391 passed, 1 skipped, 31 warnings**.

## Result

Accepted provisions now retain a database-enforced, one-to-one link to their originating provision candidate. The read-only catalogue can expose that link, allowing downstream requirements, evidence, and compliance traces to preserve the path back to the source extraction.
