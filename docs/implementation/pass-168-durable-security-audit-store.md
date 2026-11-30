# Pass 168 — Durable application security audit store

## Decision implemented

Blocked-mutation security events now have a dedicated PostgreSQL store, separate
from the rule-set lifecycle audit table. Structured JSON logging remains enabled
for forwarding to the deployment logging pipeline.

## Persistence model

Alembic revision `0039` creates `security_audit_events`. It stores only:

- Generated event ID
- Event type
- HTTP method
- Registered route template
- Denial outcome and fixed reason
- HTTP status
- Actor classification (`unverified`)
- UTC occurrence timestamp

The schema has check constraints for the fixed event contract and a short
allow-list of the six legacy mutation route templates. It does not contain
request payloads, query strings, credentials, client IPs, or caller-supplied
identifiers.

## Independent write transaction

The security-audit writer uses its own SQLAlchemy engine and session factory,
with an optional `TRADE_SECURITY_AUDIT_DATABASE_URL`. Production should point
that setting at the same PostgreSQL database using a dedicated runtime role
restricted to the security-audit table. Local development can omit it and reuse
the application database URL. The writer opens its own session and commits the
event independently of any business transaction. The API middleware dispatches
the synchronous database write through Starlette's worker thread pool so that
the database operation does not block the async event loop.

The structured JSON log includes the same event ID and timestamp plus
`security_audit_persisted`. If the database insert fails, the API emits an
error log and the structured event with `security_audit_persisted: false`;
the request still receives HTTP 503. The lock never fails open because the
audit store is unavailable. In that failure case the fallback log is not a
durable database record.

## Append-only enforcement

The migration installs PostgreSQL triggers that reject row updates, row
deletes, and table truncation. The Python repository exposes insert and bounded
read operations only. Production must use a separate migration identity and
runtime identity; the runtime identity must not own the table or schema and
must not have privileges to alter or disable the audit controls.

## Tests

- Unit tests validate the fixed event contract, timestamp requirement, bounded
  read limit, ordering, and database check constraints.
- API tests verify all six blocked routes persist one event each, malformed
  request bodies are intercepted before parsing, and HTTP 503 is preserved if
  the audit database is unavailable.
- PostgreSQL integration tests exercise the actual migration triggers for
  UPDATE, DELETE, and TRUNCATE in an isolated schema.
- A PostgreSQL transaction test verifies that an audit event remains committed
  after an unrelated, still-open transaction is rolled back.

## Operational limits

This adds durable application-level storage but does not create a central log
collector, retention schedule, tamper-evident external archive, or alerts.
Those remain deployment acceptance requirements in
`docs/security/mutation-audit-log-deployment-requirements.md`.

## Security boundary

All six legacy mutation endpoints remain locked with HTTP 503. No write route
has been re-enabled. Live Keycloak identity and per-operation authorization
verification are still outstanding.
