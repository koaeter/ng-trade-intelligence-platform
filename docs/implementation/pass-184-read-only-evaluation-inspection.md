# Pass 184 — Read-only evaluation inspection

## Objective

Expose persisted applicability traces through the API so a reviewer can inspect not only an evaluation outcome, but also the immutable rule-set and requirement revision used to produce it.

## API

### Existing evaluation results

`GET /api/v1/export-scenarios/{scenario_id}/results`

Returns the persisted result summary for each requirement evaluated for the scenario.

### Applicability traces

`GET /api/v1/export-scenarios/{scenario_id}/traces?limit=100&offset=0`

Returns persisted traces with:

- `scenario_id` and `requirement_id`
- `scenario_date`
- `temporal_result`
- `scope_result`
- `condition_result`
- `evidence_result`
- `final_result`
- `rule_set_id` and `rule_set_version`
- `requirement_revision_id`

Pagination accepts `limit` from 1 to 500 and a non-negative `offset`. An unknown scenario returns HTTP 404. Invalid pagination is rejected by FastAPI with HTTP 422. A known scenario with no persisted traces returns an empty list.

## Design and safety

- This is a read-only endpoint. It does not run an evaluation or create records.
- Trace data is read from the existing PostgreSQL trace repository.
- The endpoint checks that the scenario exists before querying its traces.
- Rule-set and requirement-revision identifiers make the evaluation's provenance inspectable.
- Historical traces may have null provenance fields because the database migration intentionally preserves older records. New revision-aware traces require both references at persistence time.
- The response is a record of what the deterministic evaluator computed from the stored fixture and rule-set. It is not a legal conclusion or proof that the fixture represents current Nigerian or destination-market law.
- All six public mutation endpoints remain locked pending verified Keycloak authentication and authorization.

## Verification

The PostgreSQL CI smoke test exercises the endpoint against the fictional cocoa-export evaluation produced by the canonical revision-aware evaluation harness. It checks the expected result, rule-set ID/version, requirement revision ID, unknown-scenario handling, and pagination validation. API unit tests cover response mapping and the 404 boundary.

## Result

Pass 184 adds an inspection path for persisted evaluation reasoning without expanding the public mutation surface.
