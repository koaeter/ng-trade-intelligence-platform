# Pass 198 — Persist provenance-linked provision candidates

**Status:** Verified in GitHub Actions  
**Date:** 2026-12-09  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48278636461

## Objective

Connect persisted extraction segments to the existing provision-candidate and human-review lifecycle without creating authoritative provisions during extraction.

## Changes

Added `ExtractProvisionCandidates` in `packages/application/source/extract_provision_candidates.py`.

The workflow:

1. Loads an artifact and requires its processing state to be `EXTRACTED`.
2. Confirms that the document belongs to the artifact's source.
3. Selects the latest persisted extraction run for the artifact.
4. Loads segments for that exact extraction run and validates their artifact/run provenance.
5. Converts non-empty segments into provision candidates.
6. Persists candidates idempotently.
7. Advances the source lifecycle from `EXTRACTED` to `CANDIDATE` only after candidate persistence.

Candidate IDs now derive from the immutable extraction-segment ID, rather than document ID plus sequence number. This avoids collisions when a document has multiple artifacts or extraction runs.

The candidate extractor is now a pure transformation. Lifecycle and persistence are handled by the application workflow after validation.

## Candidate contract

- Candidate status: `EXTRACTED`.
- Candidate type: `UNCLASSIFIED`.
- Provenance: document ID, artifact ID, extraction segment ID, and locator.
- Blank segments are skipped.
- Existing identical candidates are reused; conflicting records fail explicitly.

## Governance boundaries

- A provision candidate is not an authoritative `Provision`.
- This pass does not assign a legal classification or determine applicability.
- It does not create a requirement or rule-set revision.
- It does not publish or activate compliance rules.
- Human review remains the only path from an accepted candidate to an authoritative Provision.
- No public mutation API routes are added; all six legacy mutation endpoints remain disabled.

## Regression coverage

- Latest extraction run is selected.
- Candidate text, locator, artifact, and segment provenance are retained.
- Candidate persistence is idempotent.
- Source lifecycle advances only after successful candidate persistence.
- Artifacts outside `EXTRACTED`, mismatched source/document records, invalid segments, and sources outside the permitted lifecycle states are rejected.

## Verification

GitHub Actions run [48278636461](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48278636461) completed successfully.

- PostgreSQL migration, registry seed, evaluation, and read-only API smoke checks: passed.
- Ruff: passed.
- Mypy: passed with no issues in 25 source files.
- Pytest: **390 passed, 1 skipped, 31 warnings**.

## Result

The regulatory knowledge pipeline now reaches persisted, provenance-linked, unclassified provision candidates. The next stage is to strengthen the end-to-end human-review workflow and ensure the candidate-to-Provision transition remains fully traceable before any requirement or compliance rule can be authored.
