# Pass 236 — ClamAV daemon failure classification tests

## Objective

Lock down the scanner adapter's fail-closed classification for daemon-reported errors and connection timeouts.

## Changes

- Verify an explicit clamd `ERROR` response maps to `ScanStatus.ERROR` and retains a bounded diagnostic reason.
- Verify a connection timeout maps to `ScanStatus.UNAVAILABLE`, rather than being treated as a clean scan.

## Security boundary

These are synthetic unit tests of existing behavior. They do not change scanner protocol handling, timeout configuration, deployment, document ingestion, or protected mutation endpoints. An unavailable or erroring scanner must never be interpreted as a clean result.

## Validation

Backend and web CI are required before merge. No live ClamAV daemon or real documents are used.
