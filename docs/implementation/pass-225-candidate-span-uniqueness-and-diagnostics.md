# Pass 225 — Candidate span uniqueness and failure diagnostics

## Context

The Pass 224 structural extractor can produce multiple candidate provisions from a single persisted extraction segment. The original database constraint, introduced with the candidate registry, allowed only one row per `(document_id, extraction_segment_id)`. A real NAFDAC validation run therefore completed endpoint verification, source acquisition, malware scanning, and PDF extraction, then failed while persisting the second candidate.

## Changes

- Migration 0047 replaces the one-candidate-per-segment unique constraint with uniqueness across `document_id`, `extraction_segment_id`, `source_start`, and `source_end`.
- The SQLAlchemy model mirrors the new constraint. Existing legacy rows with both span offsets null remain valid; PostgreSQL's ordinary unique semantics allow multiple null-span rows.
- Candidate extraction remains idempotent at the application layer: deterministic candidate IDs are looked up before insert, exact existing candidates are reused, and conflicting content under the same ID is rejected. This avoids overwriting candidate status or review history.
- PostgreSQL repository integration coverage now creates two candidates with distinct spans in the same extraction segment and verifies both are returned.
- The NAFDAC validation runner writes a structured FAILED report with the failing phase and exception details before re-raising. The workflow's always-run artifact upload can therefore retain useful diagnostics without masking a failed job.

## Safety boundary

The workflow remains a validation-only pipeline. It does not start human review, assess legal status, promote requirements, or make legal conclusions. Failure reports contain exception metadata, not credentials or document contents.

## Validation

CI must verify migration 0047, the PostgreSQL integration path, the full Python suite, frontend checks, and the Docker build. The manual NAFDAC workflow must be rerun after CI passes; its result is separate from ordinary CI.
