# Pass 223 — NAFDAC real-source candidate quality assessment

## Run reviewed

- Workflow: NAFDAC real-source validation, run 4
- Run ID: 49263357081
- Commit: `74d48847f68fdee626867954b28698bb21c07a2f`
- Result: `success`
- Evidence artifact: `nafdac-validation-report`
- Artifact ID: `16738338644`
- Artifact SHA-256: `46d3e095a500af20998027aa6194732f02f8fc0e05f2b6553a29314daa3402c1`
- Source PDF SHA-256: `8b1e5be4efb46ce8ca4fa3cfea7a3c4d4f2c53f22e32cc30b247614df00f59b8`
- Acquisition: HTTP 200, 56,753 bytes, `application/pdf`
- Extraction: pypdf-extractor v1, 2 pages, no OCR, 1,935 characters
- Candidates: 2, both `EXTRACTED` and `UNCLASSIFIED`

## Evidence examined

The report contains the extracted text, both page-level extraction segments, each candidate's complete text, candidate/segment identifiers, page locators, and the acquisition and extraction provenance chain.

The candidate text was compared with the official NAFDAC PDF's indexed text for the exact registered PDF URL. This assessment is a text-level comparison; it is not a visual inspection of the PDF page images.

## Candidate findings

### Candidate 1 — page 1

The candidate preserves the document heading and the content of numbered paragraphs (1) through (4), including:
- Where the applicant applies and the intended certificate.
- The three-week submission lead time.
- Exporter/site, product/batch/weight/date/pack-size, and consignee information.
- The listed supporting documents.
- The start of the inspection and sampling provision and the first establishment parameter.

**Quality:** The extracted wording is broadly faithful to the indexed source text. It is not a well-bounded review unit. It combines document metadata, several distinct procedural requirements, a supporting-document list, and the beginning of an inspection checklist. It ends part-way through the checklist because the page ends.

### Candidate 2 — page 2

The candidate preserves the continuation of the establishment inspection parameters and the closing sentence on issuance of a Health Certificate subject to satisfactory inspection and laboratory results.

**Quality:** The text is broadly faithful to the indexed source text, but it is not independently intelligible as a review unit. It begins with item (ii), continuing a list from page 1, and closes the provision. Its meaning depends on the preceding page.

## Pipeline diagnosis

The current `ProvisionCandidateExtractor` creates exactly one candidate for each non-empty `ExtractionSegment`. The PDF extractor has produced one segment per page. Therefore, these two candidates are page-sized chunks, not clause-level or obligation-level candidates.

This is a segmentation/granularity limitation, not a failure to acquire or extract the document. The report demonstrates:
- Verified endpoint and successful acquisition.
- Stable artifact checksum and complete provenance identifiers.
- Text extraction from both pages.
- Candidate-to-segment traceability.
- No OCR invocation.

The current output is useful as a reviewable page transcript, but it does not yet demonstrate reliable clause-level candidate discovery.

## Text-level observations to preserve for review

- The source's supporting-document list appears to jump from item ii to item iv. The extraction preserves that numbering; this assessment does not silently repair it.
- The extracted text contains the split word `Ins pection` in the inspection paragraph. The indexed text renders it as `Inspection`; this may be a line-layout extraction artifact and should be checked against page imagery before treating it as a source typo.
- The report has page locators but no section headings, source character offsets, or finer-grained clause locators.
- The source's wording "parameters to be accessed" is retained as extracted. It is not silently rewritten.

## Recommended next engineering step

Keep the immutable page-level extraction segments as source evidence. Add a separate, deterministic, provenance-preserving candidate segmentation stage that can split a page segment into review units while retaining:
- Original extraction segment ID.
- Page number and parent locator.
- Character start/end offsets into the exact persisted segment text.
- Exact source substring (no paraphrase or normalization in the evidence field).
- Stable candidate IDs derived from extraction run, segment, and span.
- Continuation relationships for list items and clauses that cross page boundaries.

The first implementation should focus on safe structural boundaries (numbered clauses, list items, headings, and paragraph boundaries) and must not infer legal obligation meaning. Keep the original page candidate behaviour available as a fallback when structural segmentation is uncertain. Add tests for the NAFDAC two-page boundary, list continuity, numbering gaps, exact substring preservation, and deterministic/idempotent IDs.

## Governance boundary

No candidate was human-reviewed, accepted, rejected, classified as an authoritative provision, or promoted to a requirement in this run. The successful workflow is technical validation only. It does not establish the current legal status or applicability of this document.
