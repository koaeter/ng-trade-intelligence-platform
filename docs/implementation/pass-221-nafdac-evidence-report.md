# Pass 221 — NAFDAC evidence report artifact

## Objective

Make a successful manual NAFDAC real-source validation produce a downloadable, structured evidence report suitable for source-to-extraction review.

## Report contents

The runner writes `artifacts/nafdac-validation-report.json` after it has verified the official endpoint, acquired and scanned the PDF, persisted extraction output, and created provision candidates. The report includes:

- Source and document identity, title, official URL, endpoint verification, and lifecycle state.
- Acquisition event ID, artifact ID, SHA-256, content length, MIME/content type, requested/retrieved URL, and HTTP status.
- Extraction run ID, input checksum, extractor and version, OCR flag, page count, full extracted text, and every persisted segment with its locator and page/offset metadata.
- Every provision candidate's full text, candidate ID, document/artifact/extraction/segment IDs, candidate status/type/locator, and the matching segment text and location.
- Explicit boundaries stating that human review, legal-status assessment, candidate interpretation, and requirement promotion were not performed.

The workflow uploads this JSON as the `nafdac-validation-report` GitHub Actions artifact with a 30-day retention period. The artifact is evidence from that isolated run; the temporary PostgreSQL database and local object storage are not made durable.

## Safety and interpretation

The report preserves source and extraction evidence. It does not label extracted segments as legally valid obligations, does not make legal-status findings, and does not perform human review or requirement promotion. Candidate text is repeated alongside its source segment so a reviewer can compare them without losing the provenance relationship.

## Verification

The regular CI workflow validates the runner with Ruff, mypy, unit tests, and the backend test suite. A new manual NAFDAC workflow run is still required to exercise the live source and produce the downloadable report. The prior successful run is historical evidence and does not retroactively contain this new artifact.
