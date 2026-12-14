# Local backend demo (Windows PowerShell)

This guide brings up the current backend and a small, fictional development dataset. It does not configure Keycloak, enable mutation routes, or provide authoritative export advice.

## Prerequisites

- Windows 10/11
- Python 3.11+
- Git
- Docker Desktop with Docker Compose
- A local clone of this repository

Open PowerShell in the repository root.

## 1. Create the Python environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

If PowerShell blocks environment activation, run this for the current terminal only, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 2. Configure local development

Create the local environment file:

```powershell
Copy-Item .env.example .env
```

The example config uses the local PostgreSQL service and APP_ENV=development. Keep .env local; do not commit credentials or replace the development values with production secrets.

## 3. Start PostgreSQL only

Keycloak is not needed for the initial database-backed demo:

```powershell
docker compose up -d postgres
docker compose ps
```

Wait until the PostgreSQL service reports healthy before continuing.

## 4. Apply the schema and seed development data

```powershell
alembic upgrade head
python scripts/seed_master_data.py
python scripts/seed_regulatory_fixture.py
```

The first seed adds a small catalogue (Nigeria, Germany, Ghana, India, cocoa, and HS 2022 code 1801). The second seed adds a fictional source, document, provision, evidence record, and cocoa export requirement. Both scripts are designed to be safe to run again.

The fixture is deliberately marked as development-only and non-authoritative. It does not represent an actual Nigerian law, export procedure, or destination-market requirement.

## 5. Start the API

In the same activated environment:

```powershell
uvicorn apps.api.main:app --reload
```

Open these addresses in a browser:

- Health: http://127.0.0.1:8000/health
- Interactive API documentation: http://127.0.0.1:8000/docs

The health response confirms that the API process is running. The interactive documentation lets you inspect the currently available endpoints. It does not mean all workflows are enabled.

## 6. Start the read-only web workspace

Open a second PowerShell terminal and start the frontend:

```powershell
cd apps/web
npm install
npm run dev
```

Open http://localhost:5173. The Vite development server proxies `/api` and `/health` requests to the backend at http://127.0.0.1:8000. Keep the API running in the first terminal.

The initial page is prefilled with the registered NAFDAC guideline document ID. The local seed registers its metadata but does not acquire the PDF or create provision candidates. The candidate list will therefore remain empty until a document has completed the real-source acquisition, extraction and candidate-generation pipeline in the environment being queried. This is expected: the manual NAFDAC validation workflow uses temporary CI resources and does not populate your local database.

To verify a production build, run `npm run build` from `apps/web`.

## 7. Run the automated tests

Stop the API with Ctrl+C, then run:

```powershell
pytest
```

Some integration tests require PostgreSQL. The CI pipeline runs them against a disposable PostgreSQL 17 service.

## Current limitations

- The React + Vite frontend currently provides a read-only provision-candidate review workspace.
- Six legacy POST mutation endpoints intentionally return HTTP 503. Do not attempt to use them to create or evaluate scenarios.
- Live Keycloak token validation and positive/negative authorization verification remain outstanding.
- The fictional fixture is for software testing only, not legal or regulatory reliance.
- A successful health check is a process smoke test, not proof that every database workflow or integration works.

When the identity and authorization gates are verified, the mutation endpoints can be reconsidered through a separately reviewed security change. This guide does not authorize that change.
