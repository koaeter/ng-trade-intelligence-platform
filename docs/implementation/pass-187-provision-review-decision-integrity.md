# Pass 187 — provision review decision integrity

## Objective

Strengthen the human-review boundary between extracted provision candidates and authoritative Provision records. Extracted text remains a candidate until an explicit, valid review decision is recorded.

## Findings and changes

### 1. Constrain reviewer decisions

The candidate lifecycle includes EXTRACTED, REVIEWED, ACCEPTED, and REJECTED states. The review service previously accepted EXTRACTED as an input decision and treated any non-ACCEPTED or non-REJECTED value as REVIEWED.

The service now accepts only REVIEWED, ACCEPTED, or REJECTED as review decisions. EXTRACTED remains a candidate state, not a reviewer decision. Unsupported values fail before any review event or candidate status change.

### 2. Validate classification before recording the decision

An ACCEPTED decision requires a controlled ProvisionType. Previously, the review event was written before validating that type. An invalid classification could therefore leave a misleading review record if the caller's transaction did not roll back.

The service now validates the controlled provision type before recording the review decision. Invalid accepted decisions leave the review log, candidate status, and provision store unchanged.

### 3. Preserve governed promotion

- ACCEPTED creates a Provision from the candidate while preserving its document ID, locator, and text.
- REJECTED records the decision and does not create a Provision.
- REVIEWED records that review has occurred without promoting the candidate.
- The source advances to REVIEWED only when every candidate associated with the document is ACCEPTED or REJECTED.

## Regression coverage

- Existing acceptance and rejection paths remain covered.
- Invalid accepted provision types create neither a review event nor a Provision and leave the candidate EXTRACTED.
- EXTRACTED cannot be submitted as a reviewer decision and causes no state change.
- Existing source lifecycle completion behaviour remains covered.

## Security and authority boundaries

This pass changes application-level review validation only. It does not expose a review mutation API, create a new public write endpoint, or change the six disabled data-mutation endpoints. Reviewer identity must be bound to verified authentication before any future review API is enabled.

Accepted Provision records are still derived from source candidates and are not by themselves validated legal requirements. Requirement authoring, rule-set publication, and activation remain separate governed steps.

## Verification

GitHub Actions run [46644644544](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/46644644544) completed successfully.

- Fresh PostgreSQL 17 migration chain: all 40 revisions applied.
- Repeatable development seeds: passed.
- Canonical revision-aware PostgreSQL evaluation and trace provenance: passed.
- Read-only API smoke tests: passed.
- Ruff: passed.
- Mypy: passed.
- Pytest: **348 passed, 1 skipped, 31 warnings**.
