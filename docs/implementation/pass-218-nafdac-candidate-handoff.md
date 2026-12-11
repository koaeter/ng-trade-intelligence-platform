# Pass 218 — Extend real-source validation to provision candidates

## Change

The isolated NAFDAC validation runner now continues after successful extraction
and invokes the existing `ExtractProvisionCandidates` application service.

It uses the persisted artifact, latest extraction run, extraction segments,
document and source repositories. The service enforces artifact state, source /
document consistency, latest-run selection, segment provenance and idempotent
candidate persistence.

The runner reports candidate IDs and count, candidate classification state,
and resulting source lifecycle state.

## Governance boundary

Generated candidates remain `UNCLASSIFIED`. They are review work items, not
authoritative provisions. This runner does not submit a human review decision,
create provisions, determine legal meaning, or publish requirements.

The manual workflow still uses a fresh temporary PostgreSQL database and
temporary object storage. Its output demonstrates the full technical pipeline
for that run; it does not make the records durable in a production environment.

## Validation

The existing application-service unit tests cover latest extraction selection,
idempotency, source/document and segment provenance checks, and source lifecycle
transition. CI validates the runner and full suite. A new manual NAFDAC workflow
run is still required to verify the extended end-to-end execution.
