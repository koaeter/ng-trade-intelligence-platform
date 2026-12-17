# Pass 231 — Live R2 storage smoke check

## Purpose

Verify the configured R2 bucket without enabling document ingestion or adding
a public diagnostic endpoint. The test uses a uniquely named, tiny object and
removes it immediately after verification.

## Run where a service shell is available

```bash
python scripts/verify_r2_storage.py
```

## Run on the shell-less Render staging plan

Temporarily add the following environment variable to the staging web service:

- `TRADE_R2_STARTUP_SMOKE_CHECK=1`

Save the variable to trigger a deployment. During startup, after migrations
and seed steps but before the API process starts, the container runs the same
verification command. Its sanitised JSON result is emitted to application
logs. The check is non-blocking in this mode: on failure, it logs only the
failure status and exception type, then allows the read-only staging service
to start. It never prints credentials, object contents, request details, or
exception messages.

After inspecting the application logs, remove
`TRADE_R2_STARTUP_SMOKE_CHECK` and save again. This prevents the check from
running on later deployments. Do not leave the flag enabled.

The check requires `TRADE_STORAGE_PROVIDER=r2` and the existing
`TRADE_R2_*` settings. It verifies upload, read-after-write bytes, SHA-256
metadata, content length, and deletion.

## What this does not establish

A successful result verifies that the running service can authenticate to the
configured bucket and perform the tested object operations. It does not verify
malware scanning, retention, recovery, ingestion authorization, or legal review
controls. Ingestion remains disabled.

## Safety

- No public API route is added.
- No regulatory document or user data is uploaded.
- The test object is uniquely named and deleted immediately.
- Startup verification failure does not block the read-only staging UI.
- The temporary environment flag must be removed after the result is reviewed.
