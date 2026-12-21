# Pass 233 — Scanner memory-buffer deployment documentation

## Objective

Bring the remote scanner deployment runbook into line with the bounded in-memory upload implementation merged in Pass 232's follow-up hardening change.

## Changes

- Document the 25 MiB default request limit and configurable concurrent-scan limit.
- Explain that accepted request bodies are buffered without rollover to disk because the handler rejects an over-limit chunk before writing it.
- Clarify that requests waiting for a semaphore slot are not read into an application buffer.
- Distinguish bounded application upload buffering from total process memory requirements.
- Add the readiness endpoint to the operator verification checklist.
- Preserve the private clamd network boundary and fail-closed application ingestion gate.

## Governance

This is documentation only. It does not deploy a scanner, create a paid resource, change Render configuration, expose clamd, or enable document ingestion.

## Validation

Review the runbook against `scanner_gateway/app.py`, `docker-compose.scanner.yml`, and the merged scanner gateway implementation. Backend and web CI remain the executable validation gates for code changes.
