# Pass 226 — Cross-page context for provision-candidate review

## Objective

Provide reviewers with the immediately adjacent extraction segments from the same extraction run, so page-boundary continuations can be read without merging or altering source evidence.

## Changes

- Extend the read-only review package with ordered `PREVIOUS`, `CURRENT`, and `NEXT` context segments.
- Retain the existing `segment` response field and all candidate identifiers, text, offsets, locators, and provenance unchanged.
- Resolve context only within the candidate's verified extraction run and artifact; reject duplicate or inconsistent segment membership.
- Display adjacent segments separately from the candidate and its parent segment in the read-only web workspace.
- Add API and frontend regression tests for context display and provenance boundaries.

## Governance

Context is supplied only to aid human reading. It does not change candidate boundaries, classify text, record a review decision, or promote a requirement.

## Validation

CI results will be recorded after the branch workflow completes.
