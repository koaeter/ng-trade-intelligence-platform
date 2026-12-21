# Pass 234 — Chunked scanner upload size-limit regression test

## Objective

Verify that the scanner gateway enforces its configured request-size limit when the client streams a body without a declared Content-Length.

## Changes

- Add a chunked-body regression test with no Content-Length header.
- Confirm the gateway returns HTTP 413 when accumulated streamed bytes exceed the configured maximum.
- Assert that oversized content never reaches the malware scanner.

## Security boundary

The test exercises the existing request-stream limit; it does not change scanner deployment, request limits, authentication, or ingestion controls. The gateway must continue to reject oversized uploads regardless of whether a client declares a body length.

## Validation

Backend and web CI are required before merge. The test uses a synthetic body and a stub scanner; no real documents or external scanner are involved.
