# Pass 222 — Pre-commit and Ruff workflow

## Objective

Introduce repeatable local hygiene checks without pretending the repository-wide Ruff backlog has been resolved.

## Hooks

- `trailing-whitespace` and `end-of-file-fixer` normalise basic text-file hygiene.
- `check-yaml` validates changed YAML files.
- Ruff lint runs with `--fix` on staged Python files.
- Ruff formatter runs on staged Python files.

Ruff hooks are pinned to `v0.17.7`; pre-commit-hooks are pinned to `v6.0.0`. The `pre-commit` runner is included in development dependencies.

## Usage

Install the development dependencies, then run:

```bash
pre-commit install
pre-commit run
```

The default commit hook runs on staged files. Do not run the Ruff hooks across every historical file until the legacy Ruff backlog has been separately reviewed. CI currently runs the hooks on the actively maintained NAFDAC validation runner, the new PostgreSQL candidate repository integration test, and the deployment/workflow YAML files. This is deliberate: the repository has an acknowledged legacy Ruff backlog, so the new hook does not claim that every historical Python file is already lint-clean.

## Verification

CI runs pre-commit against the files touched in Passes 221–222. Ruff formatting and lint auto-fixes are therefore applied to the new validation and integration-test files before merge. Existing targeted Ruff gates remain in place.

## Scope

This pass does not mass-reformat the entire repository or silently rewrite unrelated legacy code. A repository-wide Ruff cleanup should be handled as a separate reviewed change set.
