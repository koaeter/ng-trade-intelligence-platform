# Database Migrations

Alembic owns persistent database schema changes. Migration revisions are
numbered and chained in `migrations/versions`; the current schema head is
`0039`.

Apply migrations with the approved migration database identity:

```bash
alembic upgrade head
```

Application model metadata is registered in `migrations/env.py`. Tests may
use `Base.metadata.create_all()` for isolated repository tests, but that does
not replace running Alembic migrations in a deployed environment.

Revision `0039` creates the dedicated `security_audit_events` table and
PostgreSQL triggers that reject updates, deletes, and truncation. Configure
`TRADE_SECURITY_AUDIT_DATABASE_URL` to use a dedicated runtime role with only
`CONNECT`, schema `USAGE`, and table `INSERT`/`SELECT` privileges. The setting
is optional for local development and otherwise falls back to the application
database URL. Production must set it explicitly. The runtime role must not own
the table or schema and must not have update, delete, truncate, trigger, or DDL
privileges. Keep the migration identity separate.
