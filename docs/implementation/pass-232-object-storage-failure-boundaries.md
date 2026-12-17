# Pass 232 — Object-storage failure-boundary tests

## Purpose

Extend the R2 adapter verification beyond the successful live round trip. These tests exercise failure handling without changing the staging bucket policy or using production credentials.

## Automated checks

- An input stream that fails partway through reading must not start a remote PutObject request or return a stored-object result.
- S3-compatible AccessDenied errors for put, get, and delete must propagate to the caller; the adapter must not convert an authorization failure into success.
- A failed remote put must propagate and must not return a StoredObject.

The tests use a fake S3 client and synthetic AccessDenied responses. They do not alter the live R2 token or bucket.

## Still requiring operator/environment verification

These unit tests do not prove that the actual R2 token is least-privileged, that public access is disabled, or that bucket lifecycle/retention and recovery settings are correct. Those remain separate staging readiness gates.

Do not enable ingestion or upload regulatory/user documents until the live bucket access policy, retention, recovery, malware scanning, and authorization gates have been reviewed and verified.
