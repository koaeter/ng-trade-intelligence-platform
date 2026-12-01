# Pass 189 — source acquisition response and URL safety

## Objective

Make tracked source acquisition distinguish successful retrieval from upstream failure and tighten the URL boundary before registered regulatory sources are fetched.

## Changes

### 1. Require a successful HTTP response

Tracked acquisition now accepts only HTTP status codes in the 2xx range. Missing status, redirects returned by custom fetchers, and 4xx/5xx responses are recorded as FAILED acquisition events rather than SUCCEEDED events.

Failed response metadata is retained where available, including the HTTP status, content type, body length, and response checksum. The acquisition attempt remains auditable without treating an error page as a regulatory source artifact.

### 2. Reject unexpected retrieval URLs

The tracked service now requires the retrieved URL to match the registered/requested URL. A custom fetcher that follows a redirect to a different URL is rejected and the attempt is recorded as failed.

The standard HTTP fetcher continues to disable automatic redirects.

### 3. Tighten HTTPS destination restrictions

The HTTP fetcher now:

- requires HTTPS;
- requires an exact host match against the configured allowlist;
- rejects URL credentials;
- permits only the default HTTPS port 443;
- rejects literal IP addresses that are not globally routable;
- keeps the existing bounded response size and timeout behaviour.

These checks reduce accidental or hostile access to non-public endpoints. The allowlist remains an operator-controlled trust boundary; DNS resolution and deployment network egress controls must also be considered before production acquisition is enabled.

## Regression coverage

- HTTP 404, 500, missing status, and 301 responses are recorded as FAILED.
- Redirected retrieval URLs are rejected.
- Nonstandard HTTPS ports are rejected.
- Private/loopback literal IP addresses are rejected even if listed in the allowlist.
- Existing HTTPS, host allowlist, credential, size, checksum, and acquisition failure tests remain covered.

## Security and authority boundaries

This pass adds no public acquisition endpoint and does not enable any mutation route. Source registration and acquisition remain governed operations. Acquired bytes remain untrusted until content validation, malware scanning, extraction, and human review have completed.

## Verification

GitHub Actions run [46645967682](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46645967682) completed successfully.

- Fresh PostgreSQL 17 migration chain: all 41 revisions applied.
- Repeatable development seeds: passed.
- Canonical revision-aware PostgreSQL evaluation and trace provenance: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed.
- Pytest: **356 passed, 1 skipped, 31 warnings**.
