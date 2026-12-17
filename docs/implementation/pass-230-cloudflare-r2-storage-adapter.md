# Pass 230 — Cloudflare R2 storage adapter

## Scope

Add a provider-specific adapter behind the existing application-level
`ObjectStorage` protocol. This pass does not create credentials, connect to
the deployed bucket, enable ingestion, or change the Render service.

## Implementation

- `R2ObjectStorage` uses the S3-compatible API through boto3.
- Uploads are streamed into a bounded-memory spooled temporary file, with
  SHA-256 calculated while reading. The digest is stored as object metadata.
- Content type and content length are sent with each upload.
- Reads return the SDK response stream; deletes target the configured bucket
  and exact object key.
- Object keys are validated against absolute paths, traversal segments,
  backslashes, empty path segments, and control characters.
- The adapter accepts an injected S3 client for deterministic unit tests.

## Configuration

Development defaults to local storage. Staging and production must explicitly
select a provider; they cannot silently fall back to the ephemeral local
filesystem.

For R2, configure these deployment secrets/settings:

- `TRADE_STORAGE_PROVIDER=r2`
- `TRADE_R2_ACCOUNT_ID` — 32-character Cloudflare account ID
- `TRADE_R2_BUCKET` — private bucket name
- `TRADE_R2_ACCESS_KEY_ID` — bucket-scoped S3 access key
- `TRADE_R2_SECRET_ACCESS_KEY` — matching secret access key

The adapter constructs the HTTPS endpoint
`https://<ACCOUNT_ID>.r2.cloudflarestorage.com` and uses region `auto`.
Do not place credentials in source control or chat. Use an R2 API token with
Object Read & Write permission scoped only to the staging bucket.

## Safety boundary

This pass intentionally does not wire the adapter into source ingestion or
Render. Before that, validate the adapter against the actual private bucket,
including upload/read-back checksum verification, denial for an unauthorized
bucket, delete behavior, and interruption/error handling. Malware scanning,
recovery/retention policy, and the expiring staging database remain separate
readiness gates.

## Verification

Unit tests cover upload metadata and digest, read stream, delete target,
unsafe-key rejection, development defaults, and the prohibition on local
storage in staging/production.
