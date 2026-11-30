# Mutation audit-log deployment requirements

## Current implementation boundary

The API writes payload-free JSON audit events through the Python logger
named `ng_trade_intelligence.security.audit` and persists them to the
`security_audit_events` PostgreSQL table using a separate SQLAlchemy engine.
When `TRADE_SECURITY_AUDIT_DATABASE_URL` is configured, the writer uses that
dedicated database identity; otherwise it falls back to the application
database URL for local development. Each log event carries
`security_audit_persisted` so operators can distinguish database persistence
from the fallback-log-only case.

The repository's current `docker-compose.yml` is a local development stack for
PostgreSQL and Keycloak. It does not define a production API deployment, central
log collector, retention policy, immutable external archive, alerting rule, or
external log-integrity mechanism. Do not treat local console output or a
successful HTTP 503 response alone as proof that an event has been durably
retained; verify the persistence indicator and the database record.

## Dedicated runtime database identity

The audit writer has a separate SQLAlchemy engine and session factory.
Database settings accept `APP_ENV` (or `TRADE_APP_ENV`) and require
`TRADE_SECURITY_AUDIT_DATABASE_URL` whenever the environment is `production`
or `prod`. Application startup fails rather than silently reusing the
general-purpose application database identity in production. In development,
the URL remains optional and the audit writer reuses the application database
URL when it is omitted.

Configure `TRADE_SECURITY_AUDIT_DATABASE_URL` to connect it as a dedicated
PostgreSQL role. Set it to the same database but a role that
does not own the audit table or schema. For example, after creating the role
with a managed password, grant only the required connection, schema, and table
privileges:

```sql
GRANT CONNECT ON DATABASE trade_intelligence TO trade_audit_writer;
GRANT USAGE ON SCHEMA public TO trade_audit_writer;
REVOKE ALL ON TABLE public.security_audit_events FROM PUBLIC;
GRANT INSERT, SELECT ON TABLE public.security_audit_events TO trade_audit_writer;
```

Do not grant `UPDATE`, `DELETE`, `TRUNCATE`, `TRIGGER`, ownership, schema
creation, or DDL privileges to the runtime role. The migration identity must
remain separate. Keep the role password in the deployment secret manager and
supply it only through `TRADE_SECURITY_AUDIT_DATABASE_URL`; never commit it to
`.env.example` or source control.

The application database URL remains responsible for domain repositories.
The audit writer uses its dedicated URL for the append-only security event
table; both URLs can point to the same PostgreSQL database while using
different credentials.

## Implemented PostgreSQL store

The application-level event table is `security_audit_events`, introduced by
Alembic revision `0039`. It stores a generated event ID, event type, HTTP
method, registered route template, outcome, reason, HTTP status, actor
classification, and UTC event timestamp. It deliberately has no actor-supplied
IDs, request body, query string, client address, cookie, or credential fields.

The API writes each row through a separate SQLAlchemy session and commits that
transaction before returning the locked-route response. The corresponding JSON
log event includes the same event ID and timestamp and reports whether database
persistence succeeded. If the database insert fails, the API still returns
HTTP 503 and emits the structured log as a fallback; this fallback is not
durable audit-store evidence.

The PostgreSQL migration installs database triggers that reject row updates,
row deletes, and table truncation. The Python repository provides only insert
and bounded read operations. The triggers are defense in depth, not a
substitute for restricted database ownership and privileges.

Before deploying the application code, apply the schema migration using the
approved migration identity:

```bash
alembic upgrade head
```

Production should use separate database identities for migrations and runtime.
The runtime identity should receive only the privileges needed to insert and
read security audit events; it should not own the table or schema and should
not have update, delete, truncate, alter, trigger-management, or ownership
privileges. The local Compose database uses one development user and is not a
production privilege model.

## Deployment acceptance requirements

Before any mutation route can be considered for re-enablement, the deployment
owner must demonstrate all of the following:

1. **Collection:** application audit events are captured from the API process
   and delivered to an approved central logging or audit service. Delivery must
   be monitored, and dropped or rejected events must raise an operational
   alert.
2. **Durability:** the approved sink acknowledges persistence before the
   deployment is considered audit-ready. The organization must define how the
   system behaves during sink outages; mutation requests must remain denied
   while the current lock is active.
3. **Integrity:** retained events are protected against unauthorized alteration
   and deletion. Use the organization's approved immutable/WORM or equivalent
   integrity controls where required.
4. **Access control:** access to audit events is restricted to authorized
   operational, security, audit, and investigation roles, with access itself
   logged where supported.
5. **Retention:** the records owner must set a retention and disposal schedule
   consistent with applicable Nigerian public-sector records, legal-hold,
   security, and privacy requirements. This repository intentionally does not
   guess a retention period.
6. **Availability and recovery:** retention, backup, restoration, and
   continuity procedures are documented and periodically tested.
7. **Redaction:** request bodies, authorization headers, cookies, query strings,
   client IP addresses, passwords, access tokens, and caller-controlled values
   remain excluded unless a separately approved and privacy-reviewed policy
   explicitly requires a field.
8. **Operational monitoring:** alert on collection failure, unexpected changes
   to the event schema, unusual blocked-write volume, and retention or storage
   capacity approaching limits.
9. **Verification:** deployment tests demonstrate that an emitted event reaches
   the approved sink, can be retrieved by an authorized investigator, and is
   protected by the required retention and integrity controls.

## Event contract

The current blocked-mutation event contains only:

- `event`
- `event_id`
- `occurred_at` (UTC ISO-8601 timestamp)
- `method`
- `route` (registered route template, not a caller-provided path value)
- `outcome`
- `reason`
- `http_status`
- `actor` (`unverified` until identity has actually been verified)

Changes to this schema require corresponding regression tests and a security
review. Do not add raw request data or credentials to improve searchability.

## Re-enablement gate

The six legacy mutation routes remain blocked with HTTP 503. Passing unit tests
or seeing an audit message in a development console does not satisfy this
deployment gate. Re-enablement requires verified live Keycloak authentication,
per-operation authorization tests, durable audit delivery and retention
evidence, database privilege review, and an explicit approval of the permission
matrix and deployment controls.
