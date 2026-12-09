# Pass 213 — Configurable ClamAV scanning boundary

## Objective

Make the malware-scanning prerequisite for immutable source-artifact storage explicit and deployable without weakening the existing fail-closed content-validation rule.

## Changes

- Added a ClamAV daemon adapter using the clamd INSTREAM protocol; content is streamed to the daemon rather than written to a temporary file.
- Added bounded chunking, maximum scan size, connection timeout, and explicit handling of CLEAN, INFECTED, UNAVAILABLE, and ERROR results.
- Added environment-backed scanner construction:
  - `TRADE_CLAMAV_HOST`
  - `TRADE_CLAMAV_PORT` (default 3310)
  - `TRADE_CLAMAV_TIMEOUT_SECONDS` (default 10)
  - `TRADE_CLAMAV_MAX_SCAN_BYTES` (default 25 MiB)
- Production configuration now fails at scanner construction if `TRADE_CLAMAV_HOST` is missing.
- Development without ClamAV continues to use the existing no-op scanner, which reports UNAVAILABLE and therefore rejects artifact storage. It does not silently accept content.
- Added tests for clean/infected results, unavailable daemon, size limit, malformed responses, and configuration behavior.

## Boundaries

This adds the scanner adapter and configuration factory; it does not deploy a ClamAV daemon or claim that a scanner is reachable. Runtime wiring must construct `ArtifactAcquisitionService` with `ContentValidationService(configured_malware_scanner())`. No source is acquired, verified, extracted, reviewed, or promoted by this pass.

The six legacy mutation endpoints remain disabled pending verified Keycloak authentication and authorization.

## Validation result

CI run [48302439798](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48302439798) passed on PostgreSQL 17 with Ruff and mypy checks and **455 passed, 1 skipped**. The scanner tests use a protocol-level fake daemon; they do not claim that a real ClamAV service has been deployed or reached.
