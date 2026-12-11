# Pass 216 — SQLAlchemy scalar-result pagination repair

## Problem

The first manual NAFDAC real-source validation run reached extraction and failed while checking whether the artifact already had an extraction run:

`AttributeError: 'ScalarResult' object has no attribute 'limit'`

The extraction-run repository applied SQL pagination to the result returned by `Session.scalars()`. SQLAlchemy applies `limit()` to the `Select` statement before execution, not to the returned `ScalarResult`.

A repository-wide review found the same defect in nine additional list methods.

## Changes

- Apply optional pagination to each SQLAlchemy `Select` statement before calling `Session.scalars()`.
- Preserve unbounded listing when `limit=None`.
- Corrected affected repositories for document relationships, document versions, acquisition events, source artifacts, extraction runs, extraction comparisons, extraction segments, extraction diffs, and extraction-diff entries.
- Added parameterized regression coverage for all ten affected list methods, with both bounded and unbounded calls.

## Verification

GitHub Actions CI run [48753517670](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48753517670) passed on 11 December 2026.

- PostgreSQL migration chain and seeded read-only smoke checks passed.
- Ruff passed.
- mypy passed.
- Test suite: 476 passed, 1 skipped.
- ClamAV service readiness passed.

The earlier code-only correction also passed CI in run [48753490516](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48753490516).

## NAFDAC workflow status

The failed NAFDAC workflow run is [48752806935](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48752806935). It reached the extraction stage after endpoint verification, acquisition, malware scanning, and storage, but failed before extraction persistence completed.

The pagination correction is now merged to `main` and CI-verified. The manual NAFDAC workflow must be dispatched again against the updated `main` branch to verify the complete real-source path. Until that run succeeds, do not claim extraction persistence or completed end-to-end validation.

Human review remains `NOT_STARTED`; requirement promotion remains `NOT_PERFORMED`. The workflow does not make legal determinations or automatically promote regulatory requirements.
