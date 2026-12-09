# Pass 192 — Unified document extraction adapter contract

**Status:** Verified in GitHub Actions  
**Date:** 2026-12-09  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48274121003

## Objective

Make the concrete document extractors usable through the application-layer `ExtractedTextService`, rather than merely testing each adapter in isolation.

## Issue found

The application contract requires each extractor to accept the source-artifact record, a binary stream, and an extraction policy. It also validates that the returned extraction result identifies the same artifact.

The PDF, HTML, DOCX, and XLSX adapters had a different method signature and returned an empty artifact ID. Their direct adapter tests could pass while the shared service could not safely use them.

## Changes

- Standardized the PDF, HTML, DOCX, and XLSX adapter signatures on the shared artifact-aware contract.
- Each adapter now returns the ID of the artifact it processed.
- Typed the adapters against the binary-stream interface expected by the application port.
- Added `default_document_extractors()` as a single deterministic registry for PDF, HTML, DOCX, XLSX, and text/CSV.
- Updated adapter tests to pass artifact metadata explicitly.
- Added a service-level test proving that the HTML adapter runs through `ExtractedTextService` and preserves artifact identity.

## Boundaries

- Original source artifacts remain the provenance authority; extracted text remains derived data.
- This pass does not publish provisions or requirements.
- This pass does not expose new mutation API routes.
- PDF extraction uses embedded text. Scanned-document OCR is not introduced by this pass.
- The initial Nigerian authority source catalogue is still only a registered source corpus. This pass does not claim that live official sources have been acquired or reviewed.
- All six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.

## Verification

GitHub Actions run [48274121003](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48274121003) completed successfully.

- Fresh PostgreSQL 17 migration chain: passed.
- Repeatable development seeds: passed.
- Canonical revision-aware evaluation harness: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed.
- Pytest: **370 passed, 1 skipped, 31 warnings**.

## Result

The shared extraction service and concrete document adapters now agree on artifact identity and invocation. This removes an integration mismatch at a critical point in the regulatory source-ingestion path. It does not yet constitute a complete live-source-to-reviewed-regulation workflow.
