# Pass 190 — enforce response-size limits across fetchers

## Objective

Ensure the source response-size policy is enforced at the tracked application boundary, not only by the standard HTTP adapter.

## Finding

The HTTPSourceFetcher enforced max_response_bytes while reading from the network. However, TrackedSourceAcquisitionService accepts the SourceFetcher protocol, so a custom adapter could return a body larger than the configured limit and still have it recorded as a successful acquisition.

## Changes

- Added a shared 25 MiB default response limit.
- TrackedSourceAcquisitionService validates the returned body length before accepting the response.
- RegisteredSourceAcquisitionService accepts an explicit maximum and passes it to the tracked service.
- Non-positive configured limits are rejected during service construction.
- Oversized responses are recorded as FAILED with their available response metadata; they are not returned as successful acquisitions.

## Regression coverage

A custom fetcher returning a four-byte body against a three-byte limit is rejected, and its acquisition event is recorded as FAILED.

## Security and authority boundaries

This closes a policy-bypass path for alternate fetcher implementations. The standard HTTP adapter still enforces the limit while streaming, which prevents it from buffering an oversized response in the first place. The application-level check is a second boundary for custom fetchers.

No acquisition endpoint or mutation route is enabled.

## Verification

GitHub Actions run [46646870120](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46646870120) completed successfully.

- Fresh PostgreSQL 17 migration chain: all 41 revisions applied.
- Repeatable development seeds: passed.
- Canonical revision-aware PostgreSQL evaluation and trace provenance: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed.
- Pytest: **357 passed, 1 skipped, 31 warnings**.
