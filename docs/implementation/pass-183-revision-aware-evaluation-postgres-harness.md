# Pass 183 — revision-aware evaluation on PostgreSQL

## Objective

Prove that the canonical revision-aware evaluation path works against a real PostgreSQL database, rather than relying only on unit-test doubles. Keep public mutation APIs disabled while doing so.

## What changed

### Trace provenance

Applicability traces now carry two explicit references:

- `rule_set_id`: the exact rule-set version selected for evaluation
- `requirement_revision_id`: the immutable requirement revision evaluated

Migration `0040` adds nullable foreign-key columns to preserve historical trace rows created before these identifiers were captured. New writes through `SqlAlchemyApplicabilityTraceRepository` reject traces that omit either reference. Trace reads return both identifiers.

This closes a traceability gap: a requirement ID and a display version string alone do not identify the exact immutable revision used by an evaluation.

### Fictional PostgreSQL demonstration

`scripts/run_revision_evaluation_demo.py` runs only against an isolated development database. It:

1. Loads the existing fictional cocoa-export requirement and evidence fixture.
2. Snapshots the requirement into immutable revision `dev-export-document-requirement:demo-1`.
3. Creates a revision-scoped rule tree requiring `CERTIFICATE_AVAILABLE = TRUE`.
4. Creates a rule-set version, validates it, publishes it, and activates it through the existing lifecycle service.
5. Creates a fictional Nigeria-to-Germany cocoa export scenario.
6. Evaluates it through `RevisionAwareEvaluationService`, using the active rule-set membership, immutable revision, rule tree, and verified development evidence.
7. Persists the evaluation and provenance-linked trace in PostgreSQL.

The migration-created `rule-set-initial` bootstrap version is empty. In the isolated CI development database only, the fixture retires that empty bootstrap version before activating the demo rule set. The script refuses to replace any other populated active rule set.

The script can be run twice: the second run verifies the already-persisted result rather than creating duplicate evaluations or traces.

## CI verification

The workflow now:

- Applies the complete 40-revision migration chain to a fresh PostgreSQL 17 database.
- Seeds master and fictional regulatory data.
- Runs the revision-aware evaluation demonstration twice.
- Asserts exactly one demo scenario, immutable requirement revision, demo rule set, membership, evaluation, and trace.
- Verifies that the persisted trace points to the expected rule-set ID and requirement-revision ID and records the expected fixture result.
- Confirms that exactly one rule set is active.
- Continues to smoke-test the existing read-only API routes and run the full test suite.

## Boundaries and limitations

- The cocoa-export scenario, requirement, evidence, rule tree, and rule-set version are fictional development fixtures. They are not Nigerian law, official guidance, or export advice.
- An `APPLICABLE` result means only that this artificial fixture satisfied the deterministic test conditions and had verified fixture evidence.
- The harness calls application services and repositories directly. It does not expose or enable public POST endpoints.
- All six legacy mutation endpoints remain locked pending verified Keycloak authentication, authorization, and audit controls.
- No live Keycloak instance is required for this CI test.
- The existing requirement candidate-search endpoint remains a legacy catalogue candidate filter; it is not the canonical revision-aware evaluation engine.
- The web frontend remains deferred until the backend workflow and its data boundaries are further reconciled.

## Next engineering focus

1. Add read-only inspection of persisted evaluation results and their full provenance, without exposing a mutation route.
2. Reconcile candidate discovery with active rule-set memberships and immutable revisions, so candidate search and evaluation cannot silently use different requirement versions.
3. Expand deterministic tests for unknown facts, non-matching scope, missing evidence, unverified evidence, expired revisions, and multiple requirements.
4. Build a controlled ingestion and human-review workflow for official source material before treating any extracted content as an approved rule.
