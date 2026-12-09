# Pass 194 — Seed the Nigerian authority and source registry

**Status:** Verified in GitHub Actions  
**Date:** 2026-12-09  
**Workflow run:** https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48274936880

## Objective

Persist the initial Nigerian authority and regulatory-source corpus in PostgreSQL through a repeatable development/initialization script.

## Changes

Added `scripts/seed_nigerian_source_registry.py`. It seeds, in dependency order:

1. Nigeria jurisdiction record.
2. Eight Nigerian authority records.
3. Fifteen authority endpoint records.
4. Nine source registrations.
5. Nine document metadata records.

The seed is idempotent. Existing matching records are retained; an existing record with the same ID but different content causes an explicit failure instead of being silently overwritten.

The script is included in the development script documentation and Ruff CI checks. GitHub Actions now executes it twice against a fresh PostgreSQL database, checks the expected record counts, and smoke-tests visibility of the seeded source catalogue through the read-only API.

## Governance boundaries

- New endpoints retain `UNVERIFIED` status.
- New sources retain `DISCOVERED` status.
- Document records are metadata registrations, not proof that document content has been acquired.
- The seed does not download source material, run extraction, create provisions, or publish requirements.
- It does not bypass Keycloak or re-enable any of the six disabled mutation endpoints.
- The existing fictional development fixture remains separately identified and non-authoritative.

## Verification

GitHub Actions run [48274936880](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48274936880) completed successfully.

PostgreSQL verified these counts after running the seed scripts twice:

- Jurisdictions: 1
- Authorities: 8
- Authority endpoints: 15
- Sources: 10 (nine initial Nigerian sources plus the separate fictional fixture)
- Documents: 10 (nine initial document metadata records plus the separate fictional fixture)

The full suite also passed:

- Fresh PostgreSQL migration chain: passed.
- Repeatable master-data, Nigerian registry, and fictional fixture seeds: passed.
- Canonical revision-aware evaluation: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed.
- Pytest: **373 passed, 1 skipped, 31 warnings**.

## Result

The Nigerian source corpus is now persisted in the testable PostgreSQL setup and visible through the read-only catalogue. It is ready for controlled verification and acquisition work, but none of its sources should yet be treated as acquired, reviewed, or legally authoritative.
