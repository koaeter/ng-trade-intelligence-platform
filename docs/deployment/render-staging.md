# Render staging deployment

This deployment is a protected, non-production review environment for the
read-only React workspace and FastAPI API.

## Security boundary

- The React application and API are served from one origin by the FastAPI
  container.
- HTTP Basic Auth protects the application, API, API documentation and all
  other routes. Only `GET /health` (and `HEAD /health`) is exempt for Render's
  health probe.
- Render provides HTTPS for the public service URL. Do not use the service over
  an unencrypted custom proxy or share staging credentials.
- The six legacy mutation endpoints remain disabled. Staging Basic Auth is not
  a replacement for Keycloak authentication/authorization.
- No production credentials, source binaries, or production data belong here.
- The container filesystem is ephemeral. The database is a separate managed
  PostgreSQL resource.

## Create the staging environment

1. In Render, choose **New → Blueprint** and select the connected
   `koaeter/ng-trade-intelligence-platform` repository.
2. Select the repository's default branch and review the resources in
   `render.yaml`: one Free Docker web service and one Free PostgreSQL database,
   both in Frankfurt.
3. Render will request values for
   `STAGING_BASIC_AUTH_USERNAME` and `STAGING_BASIC_AUTH_PASSWORD`. Set a
   unique staging-only username and a long, randomly generated password. Do not
   reuse a personal, work, GitHub, or Render password.
4. Review the plan and any displayed costs before confirming Blueprint
   creation. Do not upgrade resources or add paid services without an explicit
   decision.
5. The first container start applies the Alembic migrations and idempotently
   seeds the master-data and Nigerian source-registry metadata. It does not
   acquire the NAFDAC PDF or create provision candidates.
6. Wait for the deployment to become Live, then open the service URL. The
   browser should prompt for the staging username and password. The public
   `/health` endpoint is only a process health probe; it does not prove that
   database-backed review data exists.

## Free-tier limitations

Render's Free web services spin down after 15 minutes without inbound traffic
and can take about a minute to wake. Their local files are ephemeral. Free
Render Postgres has a 1 GB limit, expires 30 days after creation, and has no
backups. It is suitable only for a short-lived staging demonstration. Export
or migrate any data worth keeping before the expiry date; do not rely on this
database as a durable environment.

See [Render's free-instance limitations](https://render.com/docs/free).

## Data expected on first deployment

The seed scripts create catalogue metadata, including the NAFDAC source and
document registration. They intentionally do not import the earlier
GitHub Actions NAFDAC validation run: that run used temporary PostgreSQL and
object storage, and its candidates were not persisted into this Render
database. The review interface can therefore show an empty candidate list
until a separate, explicitly run staging acquisition/extraction workflow
persists real candidate records and their artifacts.

## Operational limits

- No production data or production credentials.
- No object-storage integration or durable artifact upload is configured yet.
- No ClamAV daemon is deployed in this initial read-only slice; do not enable
  source acquisition or artifact ingestion on this service until the malware
  scanning and object-storage dependencies are deployed and tested.
- No Keycloak server is deployed. Mutation routes remain locked.
- Keep the Render service and database in the same region.
