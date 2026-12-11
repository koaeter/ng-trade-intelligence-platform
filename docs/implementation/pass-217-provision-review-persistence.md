# Pass 217 — Provision candidate review persistence repair

## Finding

A repository-level defect was found in `SqlAlchemyProvisionCandidateReviewRepository.add`.
It passed `scope_is_general` into `ProvisionCandidateReviewModel`, although that
field does not exist on the model and the local variable was not defined. Any
persisted provision-candidate review would therefore fail before the review
history row could be flushed.

This was not exposed by the application-service tests because those tests use
an in-memory review repository rather than the SQLAlchemy implementation.

## Change

- Removed the unsupported `scope_is_general` constructor argument.
- Added an infrastructure regression test that exercises the SQLAlchemy
  repository with a capturing session and asserts every persisted field.
- Kept the provision review model unchanged: provision-candidate review does
  not make a scope-general classification. Scope governance belongs to the
  separate requirement-candidate review workflow.

## Governance boundary

This repair does not approve any NAFDAC text, create a provision, publish a
requirement, or change source lifecycle state. It restores persistence for
review decisions that are explicitly submitted through the governed review
service. Existing read-only candidate and review-history APIs remain read-only.

## Validation

The regression test and full CI suite are run on the commit. Results are
recorded after the workflow completes.
