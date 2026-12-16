# Pass 227 — Review context boundary regression coverage

## Objective

Close the boundary-test gap identified after Pass 226 by verifying that adjacent extraction context behaves correctly at the beginning and end of a document extraction.

## Changes

- Extend the PostgreSQL-backed review-package integration test with candidates located on the first and last extraction segments.
- Verify that the first segment returns itself as `CURRENT` and the next segment as `NEXT`, without a phantom previous segment.
- Verify that the last segment returns the previous segment as `PREVIOUS` and itself as `CURRENT`, without a phantom next segment.
- Retain the existing middle-segment assertion and exact candidate/provenance checks.

## Governance

These tests validate presentation context only. They do not merge segments, change candidate spans, interpret legal text, or enable review mutations.

## Validation

CI results will be recorded after the pull-request workflow completes.
