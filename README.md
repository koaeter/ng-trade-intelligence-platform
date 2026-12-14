# NG Trade Intelligence Platform

AI-assisted platform for Nigerian trade regulations, agreements, market access, and international trade intelligence.

## Purpose

The platform is being built to bring together Nigerian export and trade regulatory information with international trade rules, market-access requirements, and trade data.

The intended system combines:

- Nigerian laws, regulations, guidelines, procedures, standards, circulars, and related instruments
- Treaties, agreements, protocols, MOUs, and other international and regional trade instruments
- Trade and market data from sources such as WTO, ITC, UN Comtrade, and official datasets
- A regulatory knowledge graph and evidence-linked knowledge base
- Retrieval-Augmented Generation (RAG) and, later, GraphRAG
- Deterministic domain logic for trade and compliance rules
- AI-assisted analysis, search, explanation, and intelligence

## Core principle

**AI is not the source of truth.**

Authoritative source documents and structured data must remain separately stored, versioned, traceable, and auditable. AI services are intended to work from those sources and present evidence-grounded results. A development fixture is not a legal instrument and must never be treated as authoritative regulatory guidance.

## Current implementation status

This repository has progressed beyond the initial architecture stage:

- A FastAPI backend is implemented, with health and API documentation endpoints.
- Pass 192 aligns the PDF, HTML, DOCX, XLSX, and text/CSV extraction adapters with the shared artifact-aware extraction contract. A default extractor registry is available, and service-level coverage verifies that extracted output retains the originating artifact ID. This is text extraction, not OCR; scanned-document OCR remains a separate capability to integrate and validate.
- Pass 193 aligns each initial Nigerian source registration with an authority endpoint whose URL exactly matches the registered source URL. This is required for safe registered-source acquisition; endpoint verification and content acquisition remain separate steps.
- Pass 194 adds an idempotent PostgreSQL seed for the Nigerian jurisdiction, eight authorities, fifteen authority endpoints, nine source registrations, and nine document metadata records. It leaves endpoints UNVERIFIED and sources DISCOVERED; it does not download, review, or publish source content.
- Pass 195 closes the verification-to-acquisition trust boundary: endpoint verification now requires a bounded 2xx response from the exact registered URL, and registered-source acquisition refuses inactive, unverified, missing, or URL-mismatched endpoints.
- Pass 196 adds an application workflow that connects a registered source and its associated document to verified-source acquisition and immutable artifact ingestion. It validates the source/document relationship before any fetch and carries the acquisition-event ID into artifact persistence. It deliberately stops at raw artifact storage; extraction and legal review remain separate stages.
- Pass 197 connects acquired artifacts to bounded text extraction and persists the extracted text, extraction run, and stable segments. The artifact processing state and source lifecycle advance to EXTRACTED only after those records are persisted; duplicate initial extraction is rejected and re-extraction remains a separate comparison workflow.
- Pass 198 creates and persists unclassified provision candidates from the latest extraction run's stable segments. Candidate IDs derive from segment IDs, persistence is idempotent, and source lifecycle advances to CANDIDATE only after candidate persistence. Only the existing human-review process can turn an accepted candidate into a Provision.
- Pass 199 preserves the accepted candidate ID directly on the resulting Provision, with a nullable unique foreign key to the candidate. This keeps legacy provisions valid while preventing one candidate from producing multiple authoritative provisions; the read-only provision and document-provision catalogues expose the provenance link.
- Pass 200 adds a paginated read-only provision-candidate catalogue at `GET /api/v1/provision-candidates?document_id=...`. It exposes candidate text, classification state, and document/artifact/extraction-segment provenance without enabling candidate review mutations.
- Pass 201 adds paginated read-only review history at `GET /api/v1/provision-candidates/{candidate_id}/reviews`. It exposes the reviewer reference, decision, reason, and timestamp for an existing candidate, while leaving all review actions in the governed application service and keeping mutation routes disabled.
- Pass 202 adds an application workflow that creates a persisted requirement candidate from an existing accepted Provision. Creation is idempotent, preserves any existing candidate review state, rejects conflicting provenance/content, and does not infer scope or create an authoritative Requirement.
- Pass 203 adds a paginated read-only requirement-candidate catalogue at `GET /api/v1/requirement-candidates?provision_id=...`, allowing clients to inspect the candidate linked to an accepted Provision without exposing mutation operations.
- Pass 204 adds an application workflow for attaching normalized product, HS-code, origin, destination, date, and condition scope proposals to requirement candidates. It is idempotent, rejects conflicts, and does not approve candidates or create authoritative requirements.
- Pass 205 adds `GET /api/v1/requirement-candidates/{candidate_id}/scope` to expose attached normalized scope proposals to read-only clients without treating them as reviewed or approved applicability rules.
- Pass 206 adds a governed preliminary human-review service for requirement candidates. REVIEWED requires an existing scope proposal and explicit scope-review confirmation; REJECTED can be recorded without scope. ACCEPTED is reserved for a future promotion workflow that creates the authoritative Requirement. Migration 0043 persists each new review decision and adds PostgreSQL append-only protection; legacy events retain a NULL decision because their historical outcomes were not stored.
- Pass 207 adds `GET /api/v1/requirement-candidates/{candidate_id}/reviews`, exposing the reviewer, scope-review flag, timestamp, and recorded decision. Legacy review events with no stored decision are returned as unknown rather than guessed.
- Pass 208 distinguishes specific, explicitly general, and incomplete requirement scopes. Empty scope is never assumed to mean general applicability; REVIEWED requires a specific scope or an explicit general declaration. Migration 0044 preserves legacy empty scopes as incomplete and snapshots the classification in new review events.
- Domain and persistence layers cover source documents, provisions, evidence, products, HS codes, requirements, export scenarios, and regulatory rule-set lifecycle.
- Alembic migrations manage the relational schema.
- Keycloak realm/client configuration and token-verification components are present.
- Security audit events have a durable PostgreSQL store and production identity guard.
- A controlled, fictional cocoa-export fixture is available for development setup.
- Pass 191 introduces a provider-independent AI document-analysis service and configurable OpenAI-compatible adapter. It validates structured summaries and proposed obligations, requires exact quotations linked to extracted source fragments, and labels all results as unreviewed and non-authoritative. Live inference remains opt-in and requires deployment credentials; the tests use a fake provider and do not require a model account.
- Read-only, database-paginated catalogues are available for sources, documents, provisions, evidence, and requirements.
- Provenance can be traversed from source to documents, document to provisions, and provision to evidence.
- The requirement candidate-search endpoint now reads only from the active rule-set's immutable requirement-revision memberships, using the same revision snapshot as canonical evaluation. It returns the rule-set ID/version and requirement revision ID with each candidate; explicit scope mismatches and out-of-date revisions are excluded, while incomplete scope remains visible for review. It does not make a compliance determination.
- GitHub Actions verifies all 44 migrations against a fresh PostgreSQL 17 database, runs the development seeds idempotently, and smoke-tests the database-backed read-only API, including scenario evaluation trace inspection.
- A separate PostgreSQL CI harness now exercises the canonical revision-aware evaluator: it creates an immutable requirement revision, validates/publishes/activates a rule-set version, evaluates a fictional cocoa-export scenario against a rule tree and verified evidence, and persists a trace linked to both the exact rule-set and requirement revision.
- Persisted evaluation results are available through `GET /api/v1/export-scenarios/{scenario_id}/results`; detailed applicability traces are available through the paginated read-only `GET /api/v1/export-scenarios/{scenario_id}/traces` endpoint, including rule-set and immutable requirement-revision provenance.
- The evaluation harness is idempotent and verifies that rerunning it does not duplicate scenarios, evaluations, or traces. Its fixture is explicitly fictional and non-authoritative.
- The latest verified suite reports 436 passed tests, 1 expected opt-in live-Keycloak test skipped, and 31 warnings. Pass 186 covers exclusive requirement end dates and missing or mismatched referenced evidence. Pass 187 validates human-review decisions before recording them. Pass 188 adds database constraints and append-only PostgreSQL protection for provision review history. Pass 189 requires successful HTTP responses and exact registered retrieval URLs, and tightens HTTPS host/port/IP checks. Pass 190 enforces response-size limits across standard and custom fetchers. Ruff and mypy checks cover the actively maintained security, API, evaluation, review, and acquisition boundaries. Pass 194 also runs the Nigerian registry seed twice against fresh PostgreSQL in CI and verifies exact row counts and read-only source-catalogue visibility.

**Security limitation:** the six legacy data-mutation API endpoints remain deliberately disabled with HTTP 503 until live Keycloak authentication and per-operation authorization have been verified. Read-only API exploration and health checks are available; the CI demonstration is not a production-ready compliance workflow or legal determination service.

The first AI service is an application-layer capability, not yet exposed as a public API workflow or persisted in the database. The next implementation step is a controlled read-only query path over existing extracted text. No AI-generated output can create or activate regulatory rules.

The web application now has a first read-only review vertical slice. Broader exporter, analyst, administration and market-intelligence workflows remain future work. The web build is checked independently in CI. The canonical evaluation path has a CI-only PostgreSQL demonstration, but no public scenario-creation or evaluation endpoint is enabled.

## Protected staging deployment

A Render Blueprint, Docker image and HTTP Basic Auth staging gate are available for a
short-lived, read-only review environment. See the
[Render staging deployment guide](docs/deployment/render-staging.md) before creating
resources. Free Render Postgres expires after 30 days and has no backups; this is not
a production deployment.

## Local development

Use Python 3.11 or newer, Docker Desktop with Docker Compose, and follow the [local backend demo guide](docs/development/local-backend-demo.md).

The guide starts PostgreSQL without requiring Keycloak, applies the database migrations, loads clearly labelled fictional development data, and starts the API. Do not use the fixture as real export advice.

## Working principles

1. Preserve source provenance and document version history.
2. Separate source evidence from extracted text, candidate interpretations, and approved domain rules.
3. Keep compliance decisions deterministic, reviewable, and traceable to evidence.
4. Treat AI output as assistance, not legal authority.
5. Keep mutation access disabled until authentication, authorization, and audit controls are verified.
6. Validate the system incrementally with automated tests and realistic development fixtures.
\n- Pass 209 hardens the application-layer promotion of requirement candidates. Promotion requires the latest human review to match the current scope classification, explicit general-scope reconfirmation where applicable, resolved catalogue references, and verified evidence linked to the source document or provision. Free-text scope conditions block promotion until represented structurally. No public mutation endpoint is enabled.\n
- Pass 210 exposes structured condition proposals through a read-only candidate endpoint and adds an application service that binds proposals to an explicitly authored rule tree. The tree must contain every proposed condition exactly once, and AND/OR/NOT grouping is never inferred. The service remains behind the existing disabled mutation boundary.
