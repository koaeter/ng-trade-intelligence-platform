# Pass 191 — AI document-analysis foundation

## Objective

Introduce the first executable AI capability without weakening the platform's source-of-truth, provenance, or security boundaries.

## Delivered

- Provider-independent application contracts for document analysis.
- A configurable OpenAI-compatible chat-completions adapter. The endpoint, model, API key, timeout, and output limit are supplied by deployment configuration; no provider credentials are committed.
- Structured output validation for document type, summary, topics, proposed obligations, and uncertainty notes.
- Every proposed obligation must cite one or more exact quotations from an identified extracted source fragment. The application rejects unknown fragment IDs and quotations that do not occur verbatim in the referenced fragment.
- Source document ID, artifact ID, SHA-256 checksum, title, and jurisdiction are carried into the result.
- Results are explicitly marked as review-required and non-authoritative.
- The prompt treats document content as untrusted data and instructs the model not to follow instructions embedded in source documents.
- Input fragment count, individual fragment length, total analysis input, output structure, and citation count are bounded.

## Deliberate boundaries

- This pass does not add a public API route or persist AI output. The six legacy mutation endpoints remain locked, and this pass adds no new mutation route.
- It does not create or approve Provision, Requirement, or rule-set records.
- It does not make legal interpretations or compliance determinations.
- OCR, PDF/DOCX/XLSX extraction, extraction runs, immutable artifacts, and provenance already exist as upstream capabilities. AI consumes their bounded text fragments; it does not replace them.
- The adapter uses an OpenAI-compatible protocol to avoid binding the application layer to one model vendor. A deployment still needs to select a provider endpoint, model, and secret-management method before live inference can run.

## Verification

Unit tests cover structured output, valid source citations, unknown fragments, fabricated quotations, duplicate fragment IDs, input limits, HTTPS configuration, request construction, and prompt-injection boundary instructions.

The provider tests use a local fake response. They do not require network access, a model account, or API credentials, and do not claim to verify model quality.

## Next

Add a controlled, read-only analysis query path that retrieves existing extracted fragments and invokes the configured provider, while keeping all generated content clearly labelled as unreviewed AI assistance. Before any public write workflow is introduced, design explicit authorization, audit, retention, and reviewer acceptance controls.
