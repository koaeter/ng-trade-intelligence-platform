# Pass 169 — Dedicated security-audit database identity

## Change

The security-audit writer now has a separate SQLAlchemy engine and session
factory from the application's domain-data connection.

Configure `TRADE_SECURITY_AUDIT_DATABASE_URL` to point to the same PostgreSQL
database using a dedicated runtime identity. This identity should have only
the privileges needed for connection, schema usage, and insert/select access
to `security_audit_events`. It must not own the table or schema and must not
have update, delete, truncate, trigger-management, or DDL privileges.

When the setting is omitted, the local-development default reuses the
application database URL. Production must configure the dedicated URL
explicitly and keep its password in the deployment secret manager. Database
settings now reject `APP_ENV=production` or `APP_ENV=prod` when the dedicated
audit URL is absent.

## Runtime behavior

- Domain repositories continue to use `TRADE_DATABASE_URL`.
- The blocked-mutation audit writer uses `TRADE_SECURITY_AUDIT_DATABASE_URL`
  when configured.
- The audit write is still committed in a separate session and transaction.
- If the dedicated audit connection cannot persist the event, the API still
  denies the mutation with HTTP 503 and emits the structured fallback log.
- No mutation route has been re-enabled.

## Verification

The security-audit unit/API tests use an isolated SQLite session factory via a
shared pytest fixture. The PostgreSQL integration tests continue to verify
the actual table constraints and append-only triggers. CI lint and mypy gates
now include the database settings and session factory modules.

## Deployment gate

Set up the dedicated database role, grant only the privileges documented in
`docs/security/mutation-audit-log-deployment-requirements.md`, set
`TRADE_SECURITY_AUDIT_DATABASE_URL`, and verify its connection and persistence
in the deployment environment before considering any mutation-route unlock.
