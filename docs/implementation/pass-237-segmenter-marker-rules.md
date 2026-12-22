# Pass 237 — Segmenter marker rules

## Objective

Remove the known false splits and misses in structural provision-candidate segmentation before any candidate is reviewed. Candidate IDs derive from the parent segment ID and character offsets, so changing the rules after review starts would orphan reviewed candidates.

## Problems observed

Probing the pass 224 segmenter with synthetic text showed:

- Lettered lists `(a)`–`(e)` were handled inconsistently: `(a)` and `(b)` were not boundaries, `(c)` and `(d)` were (they look like roman numerals), and `(e)` was merged into `(d)`.
- A marker alone on its own line, such as `(1)` followed by the text on the next line, was not a boundary.
- A wrapped line that began with a year (`2027. Renewal ...`) or an uppercase initial (`A. Okafor ...`) was split as if it were a list item.

## Changes

- Parenthesised markers accept 1–3 digits, any single letter, or a multi-letter roman numeral (`(1)`, `(a)`, `(C)`, `(iv)`).
- Bare numeric markers accept at most three digits, so four-digit years are not list items.
- Bare single lowercase letters accept `.` or `)`. A bare single uppercase letter counts only with `)`, because `A.` is ambiguous with an initial.
- Bare multi-letter roman numerals are limited to `i`, `v`, `x` and `l`, so ordinary words are not read as markers.
- A marker may stand alone on its line when non-blank text follows on the next line. Such a marker stays in the same candidate as that text, so there are no marker-only stub candidates, including for stacked markers like `(1)` then `(a) ...`.
- CRLF line endings and trailing spaces after a marker are handled.

Candidate text is still an exact substring of the parent segment. Offsets, locators and ID derivation are unchanged.

## Known limits

- Rules are per marker. There is no check that markers form a consecutive sequence, so a wrapped line that happens to start with `12.` or `(b)` is still split.
- Top-level uppercase headings such as `A. Definitions` and `I. Introduction` are not boundaries on their own. They normally follow a blank line, which is already a boundary.
- A marker alone on the last line of a segment is not a boundary and stays with the preceding text.
- Structure only: nothing is classified, interpreted or promoted.

## Tests

`tests/unit/application/test_provision_extraction_markers.py` covers lettered lists, each marker style, own-line markers (including CRLF and stacked markers), markers with nothing after them, year and initial false-split cases, roman-looking words, and deterministic IDs and offsets. The new file is added to the CI Ruff list.

## Next

Re-run the NAFDAC real-source workflow and read the candidate report against the PDF pages. Only after that comparison should the segmentation rules be expanded again, and before any reviewer records a decision on a candidate.
