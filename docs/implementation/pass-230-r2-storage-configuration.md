# Pass 230 — R2 storage adapter hardening and configuration

## Implementation

The existing S3-compatible adapter now streams uploads through an 8 MiB
spooled temporary file, computes SHA-256 while reading, and stores the digest
as object metadata. It also supplies content length and optional content type.
The S3 client uses SigV4 and path-style addressing.

The adapter rejects absolute paths, traversal segments, backslashes, empty
path segments, and control characters in object keys. HTTPS endpoints must
include a valid hostname.

## Environment configuration

The environment-backed factory keeps local object storage available only for
development and tests. Staging and production must explicitly choose R2 and
cannot silently fall back to the ephemeral container filesystem.

Required settings:

- `TRADE_STORAGE_PROVIDER=r2`
- `TRADE_R2_ACCOUNT_ID`
- `TRADE_R2_BUCKET`
- `TRADE_R2_ACCESS_KEY_ID`
- `TRADE_R2_SECRET_ACCESS_KEY`

The factory derives the S3 endpoint from the Cloudflare account ID and uses
region `auto`. The R2 token must have Object Read & Write permission scoped
to the staging bucket only. Keep the bucket private and store the credentials
as Render secrets, never in source control or chat.

## Not yet enabled

The factory is not yet wired into the ingestion path or Render environment.
This pass does not create tokens, connect to the live bucket, change Render,
or enable ingestion. The next live integration test must verify upload,
read-after-write bytes and SHA-256 metadata, denied access outside the bucket,
and deletion. Malware scanning and recovery/retention remain independent
gates.
