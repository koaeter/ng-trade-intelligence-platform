# Pass 219 — Read-only provision-candidate review package

## Change

Added `GET /api/v1/provision-candidates/{candidate_id}/review-package`.

The endpoint assembles a read-only review context containing:

- Candidate text, classification and status.
- Registered source identity, authority URL and lifecycle status.
- Document title, type and available publication/effectivity metadata.
- Acquired artifact kind, SHA-256 checksum, MIME type, filename, acquisition time and acquisition-event reference.
- The exact extraction run, including extractor/version, input checksum and OCR flag.
- The exact extraction segment, including page, section, offsets and locator.
- Paginated candidate review history.

Review history pagination uses `review_limit` (1–500, default 100) and `review_offset` (default 0).

## Provenance integrity

The endpoint does not merely join records by candidate ID. It verifies that:

1. The artifact belongs to the candidate's document and the document's source.
2. The extraction segment belongs to the candidate's artifact.
3. The segment text and locator match the candidate snapshot.
4. The segment identifies an extraction run.
5. The extraction run belongs to the same artifact.

A missing candidate returns 404. Missing or inconsistent provenance returns 409. This avoids presenting a plausible but misleading review package when any link in the evidence chain is broken.

## Security and governance boundary

This is a read-only endpoint. It does not expose storage credentials or storage keys, retrieve binary files, record review decisions, change candidate status, create a Provision, or promote a requirement.

The existing mutation routes remain disabled pending verified Keycloak authentication and authorization. Reviewer identity is not asserted by this endpoint; existing review-history references are displayed as recorded.

## Validation

Unit/API tests cover successful package assembly, review-history pagination and rejection of candidate/segment content mismatch. The full CI workflow is the validation gate for the commit.
