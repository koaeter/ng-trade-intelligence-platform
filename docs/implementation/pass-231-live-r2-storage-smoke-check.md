# Pass 231 — Live R2 storage smoke check

## Purpose

Provide a one-shot operator command to verify the configured R2 bucket without
enabling document ingestion or adding a public diagnostic endpoint.

## Run on Render

After the R2 environment variables have been saved on the staging web service,
open its Shell and run:

```bash
python scripts/verify_r2_storage.py
```

The command requires `TRADE_STORAGE_PROVIDER=r2` and the four
`TRADE_R2_*` settings. It creates a uniquely named, tiny object under
`_healthchecks/r2-smoke/`, verifies read-after-write bytes, SHA-256 metadata
and content length, then deletes the object. Cleanup is attempted if a check
fails. Output contains only a pass/fail summary and check names; credentials
and object contents are never printed.

A successful result verifies that the running service can authenticate to
the configured bucket and perform object upload, read, metadata inspection and
delete. It does not verify malware scanning, retention, recovery, ingestion
authorization, or legal review controls.

## Safety

- No public API route is added.
- No document or regulatory artifact is uploaded.
- The test object is uniquely named and deleted immediately.
- Ingestion remains disabled.
