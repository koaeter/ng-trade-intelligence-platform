# NG Trade Intelligence Web

The first functional web application is a React 18 + TypeScript interface built with Vite.

## Current vertical slice: provision-candidate review

The workspace is read-only and consumes the existing FastAPI endpoints:

- `GET /health` — API connectivity indicator.
- `GET /api/v1/documents?limit=500&offset=0` — registered-document picker.
- `GET /api/v1/provision-candidates?document_id=...` — candidate catalogue.
- `GET /api/v1/provision-candidates/{candidate_id}/review-package` — candidate, registered source, document, artifact checksum, extraction run, exact segment and review history.

The initial document search is prefilled with the registered NAFDAC guideline ID. Replace it with another document ID to inspect a different document. Candidate records are paginated in groups of 100.

The interface deliberately does not offer candidate acceptance, rejection, editing, provision creation, requirement promotion, or binary artifact retrieval. The original registered authority URL is provided as an external source link. Candidate text is displayed as extracted evidence, not as an authoritative legal provision.

## Local development

Prerequisites: Node.js 22+ and npm.

Start the FastAPI backend separately using the repository's [local backend demo guide](../../docs/development/local-backend-demo.md). Then, from this directory:

```powershell
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` and `/health` to `http://127.0.0.1:8000` by default. To use another backend URL, set `TRADE_API_PROXY_TARGET` before starting Vite.

Test and build verification:

```powershell
npm test -- --run
npm run build
```

## Deployment boundary

The development proxy is not a production API gateway. A deployment must serve the frontend and route `/api` and `/health` through a same-origin reverse proxy to the FastAPI service, with TLS, appropriate access controls, request limits and security headers. Do not expose database or object-storage credentials to the browser.

The API currently exposes read-only review data. The six legacy mutation routes remain disabled pending verified Keycloak authentication and authorization. The web interface does not bypass or weaken that boundary.

## Design direction

The interface uses a restrained, editorial workspace: dark institutional header, neutral document surfaces, green evidence accents and compact provenance metadata. The responsive layout places candidate navigation beside the selected evidence package on desktop and stacks the panels on smaller screens.
