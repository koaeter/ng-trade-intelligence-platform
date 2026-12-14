# Pass 220 — First read-only web review workspace

## Objective

Establish the first functional browser application for the platform without weakening the existing authentication or mutation boundary.

## Technology

- React 18
- TypeScript
- Vite
- Browser Fetch API
- Plain CSS, with no component framework dependency

The application lives under `apps/web` and is built independently from the Python API.

## Delivered vertical slice

The first workspace is a provision-candidate review interface. It allows a user to:

1. Check whether the API health endpoint is reachable.
2. Search provision candidates by registered document ID.
3. Navigate candidate pages in groups of 100.
4. Select a candidate and load its provenance-validated review package.
5. Inspect candidate text, classification and source locator.
6. Inspect the registered authority and open its official URL.
7. Inspect document metadata, acquisition metadata and artifact SHA-256.
8. Inspect extraction engine/version, OCR status, exact segment and offsets.
9. Inspect existing review history.
10. Copy record identifiers for traceability.

The initial search field is prefilled with the NAFDAC guideline document ID. Registration of that document in a local seed does not imply that the PDF has been acquired locally or that candidates exist in that database. The real-source manual workflow uses temporary CI infrastructure; its results are not automatically copied into a developer's local database.

## API integration

The browser consumes only existing read-only routes:

- `GET /health`
- `GET /api/v1/provision-candidates?document_id=...`
- `GET /api/v1/provision-candidates/{candidate_id}/review-package`

Vite proxies `/api` and `/health` to the local FastAPI service during development. This avoids adding permissive cross-origin policy to the API. Production deployment must use a same-origin reverse proxy or an explicitly reviewed secure gateway configuration.

## Governance and security

The workspace is intentionally read-only. It has no controls or client calls for accepting/rejecting candidates, creating provisions, editing source records, publishing requirements, or evaluating scenarios. It does not retrieve private object-storage keys or binary artifact contents. The registered official source URL is displayed as an external link.

All six legacy mutation routes remain disabled pending verified Keycloak authentication, authorization and audit controls. This frontend work does not alter that decision.

## Responsive and accessibility considerations

- Desktop uses a candidate-navigation column beside the selected review package.
- Narrow layouts stack the candidate and detail panels.
- Form fields have explicit labels.
- Candidate selection uses native buttons.
- Request failures are announced through an alert region.
- The interface uses semantic sections and readable metadata labels.

## CI

A separate `web` job uses Node.js 22, installs the declared dependencies, and runs `npm run build`. The backend PostgreSQL, ClamAV, Ruff, mypy and pytest job remains independent.

## Known limitations and next steps

- No authentication UI is presented because the read-only API has not yet been placed behind verified Keycloak enforcement.
- The current candidate catalogue is scoped to one document ID per query; a broader document/source discovery experience is a separate vertical slice.
- Binary artifact preview/download is not available through this API and is intentionally not simulated.
- No review action is available until identity, authorization, audit and mutation workflows are approved.
- The UI is an initial internal workspace, not yet a complete exporter or analyst product.

Next, expand the read-only document/source discovery path and add a review-oriented document reading experience using only verified APIs. Reassess authentication integration before adding any write controls.
