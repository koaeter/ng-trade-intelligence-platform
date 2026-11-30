# Pass 170 — Production guard for security-audit database identity

## Change

Database settings now understand `APP_ENV` (and `TRADE_APP_ENV`) and enforce
a dedicated audit database connection for production. When the environment is
`production` or `prod`, settings validation fails during application startup
unless `TRADE_SECURITY_AUDIT_DATABASE_URL` is configured.

Development remains convenient: with `APP_ENV=development`, the dedicated
audit URL is optional and the audit session factory falls back to the
application database URL.

## Why this matters

The separate session factory alone would still use the general application
database credentials if no dedicated URL were configured. The production
guard prevents a deployment from silently claiming least-privilege separation
while actually using the broader application identity.

## Verification

Unit tests cover:
- Development fallback when no dedicated audit URL is configured.
- Production and `prod` startup rejection when the dedicated URL is missing.
- Production acceptance when `TRADE_SECURITY_AUDIT_DATABASE_URL` is present.

The dedicated runtime role must still be provisioned with the documented
PostgreSQL grants. The application does not create database users or store
their passwords.

## Security boundary

The six legacy mutation routes remain disabled with HTTP 503. This setting
guard does not enable mutation access and does not replace live Keycloak
authentication, per-operation authorization, migration, or deployment audit
retention requirements.
