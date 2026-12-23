# Pass 238 — Sequence-aware provision marker boundaries

## Objective

Reduce false candidate splits caused by marker-looking wrapped prose while retaining exact source spans and deterministic candidate IDs.

## Rule

- Blank-line paragraph boundaries remain unconditional.
- A marker-looking physical line becomes a list boundary only when at least two adjacent marker lines establish a consecutive sequence in the same family (numeric, alphabetic, or Roman).
- Sequences may begin midstream, for example `(b)` → `(c)` or `12.` → `13.`.
- Numeric punctuation and parenthesis styles may vary within a numeric sequence; alphabetic case and delimiter styles may vary within an alphabetic sequence.
- An isolated marker-like line, skipped ordinal, or family change does not establish a sequence and is retained with surrounding text.
- A standalone marker that is part of a confirmed sequence remains attached to its following text; marker-only candidates are not created.
- Candidate text, offsets, locators, and ID derivation remain exact and unchanged.

## Limits

This is structural segmentation only. It does not interpret legal meaning, classify provisions, assess legal status, or promote requirements. A legitimate one-item list or a list split across extraction segments may remain grouped rather than risk a false split. Roman sequence recognition is intentionally bounded to common values through twenty.

## Tests

The marker tests cover parenthesised and bare sequences, midstream sequences, isolated wrapped prose beginning with `(b)`, `12.`, and `A.`, skipped ordinals, paragraph boundaries, CRLF, standalone markers, exact substring offsets, and deterministic IDs.

## Validation

Run the focused marker tests and full CI. Before any reviewer decisions, rerun the NAFDAC real-source validation against this branch and compare the candidate report to the official PDF. This change does not perform legal interpretation, human review, or requirement promotion.
