# Pass 229 — S3-compatible object storage adapter

## Decision

Cloudflare R2 Standard is the selected initial managed object-storage target.
The application will use the S3-compatible API through a provider-neutral
adapter. Cloudflare-specific configuration is limited to the endpoint and
credentials; application services continue to depend on the
`ObjectStorage` protocol.

The R2 Standard free allowance is currently 10 GB-month, 1 million Class A
operations and 10 million Class B operations per month. Egress is free.
Usage beyond the included allowance may be billed. The free allowance is not
a spending cap, and this repository change does not create a bucket, account,
token, or paid resource.

## Implementation

- Added `S3ObjectStorage`, implementing the existing `ObjectStorage`
  protocol.
- Uses SigV4 and path-style addressing for S3-compatible endpoints.
- Requires an HTTPS endpoint and a configured private bucket.
- Rejects absolute, traversal, backslash and NUL-containing object keys.
- Persists bytes and optional content type; returns the stored key, MIME type
  and byte length.
- Returns the SDK response body as a binary stream for reads.
- Deletes only the requested object key.
- Keeps SDK client construction injectable for deterministic unit tests.
- Uses the AWS SDK for Python (boto3); no credentials are committed.

## Configuration boundary

The adapter is not wired into the staging application yet. Before wiring it,
the operator must create a private R2 bucket and a bucket-scoped token with
Object Read & Write permission. The endpoint has the form
`https://<ACCOUNT_ID>.r2.cloudflarestorage.com`; the R2 S3 region is
`auto`. Store the endpoint, bucket, access key ID and secret access key as
managed secrets/environment variables in Render. Never commit credentials or
paste them into source control.

## Verification still required before ingestion

Unit tests exercise the adapter contract using a fake S3 client. They do not
prove live R2 connectivity, bucket privacy, read-after-write integrity against
the provider, account billing configuration, deletion/retention policy,
interrupted network uploads, or backup/recovery. Those remain explicit
staging-readiness gates. Ingestion remains disabled until those checks and
the independent malware-scanning gate are complete.

## Pricing reference

Cloudflare R2 pricing: https://developers.cloudflare.com/r2/pricing/
S3 API setup: https://developers.cloudflare.com/r2/get-started/s3/
