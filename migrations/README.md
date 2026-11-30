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
PostgreSQL triggers that reject updates, deletes, and truncation. Its runtime
database identity should be separate from the migration owner and should not
have table or schema ownership privileges.
