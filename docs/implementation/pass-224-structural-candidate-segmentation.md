# Pass 224 — Structural provision-candidate segmentation

## Objective

Replace page-sized candidate generation with deterministic, source-preserving review units while retaining immutable extraction segments as the evidence layer.

## Segmentation rules

The candidate extractor now:

- Processes extraction segments in deterministic sequence/ID order.
- Splits at blank-line paragraph boundaries.
- Splits at list markers at the beginning of a physical line: numeric, parenthesized numeric, roman-numeral, and alphabetic markers.
- Does not split on sentence punctuation.
- Keeps wrapped continuation lines inside the current structural unit.
- Falls back to one candidate for a non-empty segment when no structural boundary is detected.
- Does not merge text across page/segment boundaries. This avoids inventing continuity; adjacent candidates remain traceable to their respective segments and sequence.

Candidate text is an exact substring of the parent extraction segment. Whitespace is not normalised in the stored candidate text.

## Provenance and persistence

Each candidate retains its parent extraction segment ID, artifact ID, document ID, and page/segment locator. Candidate IDs are deterministic SHA-256-derived identifiers based on the parent segment ID and the segment-relative character span.

Migration `0046_provision_candidate_source_spans` adds nullable `source_start` and `source_end` integer columns to `provision_candidates`, plus a database constraint requiring both offsets to be null (legacy rows) or a valid non-negative, non-empty span. They are offsets into the exact parent extraction segment text. Nullable values preserve compatibility with candidates created before this pass.

The read-only candidate catalogue and review-package API expose the offsets. The review-package endpoint verifies that the offsets are in bounds, the exact parent substring equals candidate text, and the candidate locator matches the parent locator and span. Legacy full-segment candidates retain the previous equality check.

The frontend displays the parent-segment offsets and allows the reviewer to expand the complete parent extraction segment. It remains read-only.

The NAFDAC validation report now includes candidate span offsets alongside the exact candidate and parent segment text.

## Deliberate limitations

- This is structural segmentation, not legal interpretation or obligation classification. Candidate type remains `UNCLASSIFIED`.
- No sentence-level or AI-based splitting is attempted.
- A list or clause that continues onto another page is not merged automatically. The two page-local fragments remain separately traceable; a future continuity-linking pass must establish an explicit, reviewable relationship rather than concatenate text heuristically.
- Headings are retained as text units when paragraph separation makes them distinct; no legal section hierarchy is inferred.
- The original extraction segments are unchanged and remain the source evidence.

## Tests

Unit tests cover paragraph and list boundaries, exact substring preservation, segment-relative offsets, deterministic IDs independent of input list order, page-local continuation handling, punctuation safety, and empty segments. API tests cover span-aware review-package verification and legacy full-segment compatibility. The migration chain and PostgreSQL integration suite verify the new persistence shape.

## Verification

CI run [#49269197631](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/49269197631) passed: full migration chain through revision 0046, repeatable PostgreSQL seeds, canonical evaluation, read-only API smoke tests, Ruff, mypy, frontend tests/build, and Docker image build. The Python suite reported 501 passed, 1 skipped, and 32 warnings.

## Governance

No candidate is accepted, rejected, classified as a legal provision, or promoted to a requirement by this segmentation pass. Human review and publication remain separate governed operations.

## Next

Run the NAFDAC validation workflow again and inspect the new candidate report. Compare the structural candidate units against the PDF pages, especially numbered paragraphs, supporting-document list items, and the inspection checklist. Only after that evidence review should the segmentation rules be expanded.
