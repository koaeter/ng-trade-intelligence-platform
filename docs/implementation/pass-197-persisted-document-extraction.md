# Pass 197 — Persist extraction output and provenance for acquired artifacts

**Status:** Verified in GitHub Actions  
**Date:** 2026-12-09  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48278636461

## Objective

Connect the bounded document extraction service to the persistent provenance repositories, so acquired source artifacts can produce durable extracted text and extraction segments.

## Changes

Added `ExtractRegisteredArtifact` in `packages/application/source/extract_registered_artifact.py`.

For an artifact in `ACQUIRED` state, the workflow:

1. Loads the source artifact.
2. Rejects missing, already-extracted, or otherwise processed artifacts.
3. Runs the configured bounded extractor.
4. Converts the result into an `ExtractedText` record and immutable `ExtractionRun`.
5. Converts extraction fragments into stable `ExtractionSegment` records.
6. Persists extracted text, the extraction run, and all segments.
7. Advances the artifact processing state to `EXTRACTED` and the source lifecycle from `ACQUIRED` to `EXTRACTED` only after those records have been added.

The source-artifact repository now exposes a narrow `set_processing_state` operation. Artifact identity, checksum, storage key, and acquisition provenance remain immutable through this operation.

## Regression coverage

- Successful text extraction persists text, run metadata, and two stable line segments.
- Artifact state advances to `EXTRACTED` after persistence.
- Missing artifacts are rejected.
- Existing extracted text or extraction runs prevent duplicate initial extraction.
- Artifacts outside the `ACQUIRED` state cannot enter the initial extraction workflow.

## Boundaries

- This pass does not add OCR. Scanned PDFs without embedded text still require a separate OCR capability.
- It does not create or approve regulatory provisions.
- It does not perform legal interpretation or activate compliance requirements.
- Re-extraction and comparison remain a separate workflow; this service is for initial extraction of an acquired artifact.
- The caller retains control of the database unit of work and transaction commit.
- No mutation API routes are added and all six legacy mutation endpoints remain disabled.

## Verification

GitHub Actions run [48277252472](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48277252472) completed successfully.

- Fresh PostgreSQL migration chain: passed.
- Repeatable development and Nigerian source registry seeds: passed.
- Canonical revision-aware evaluation: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed with no issues in 25 source files.
- Pytest: **390 passed, 1 skipped, 31 warnings**.

## Result

The platform now has a tested application path from registered source to immutable raw artifact, then to persisted extracted text and provenance segments. The next dependency is to connect these segments to provision-candidate extraction and the existing human-review lifecycle without allowing extraction or AI to publish legal knowledge.
