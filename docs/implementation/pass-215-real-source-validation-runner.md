# Pass 215 — Isolated real-source validation runner

## Objective

Provide a manually triggered, isolated workflow for the registered NAFDAC food-export guideline. The workflow uses a fresh PostgreSQL database, a real ClamAV daemon, temporary local object storage, and the existing application services.

## Execution path

1. Apply the complete database migration chain.
2. Seed the controlled Nigerian authority/source/document registry.
3. Verify the exact registered NAFDAC endpoint URL using the platform HTTP fetcher.
4. Acquire the registered document through the verified-endpoint gate.
5. Validate the PDF signature and MIME type, scan the content with ClamAV, and store the immutable artifact.
6. Persist the acquisition event, response checksum, artifact metadata, and source lifecycle transition.
7. Extract PDF text and persist the extraction run, extracted text, and page-level segments.

## Safety boundaries

- This workflow is manual (\`workflow_dispatch\`) and does not run on every push or pull request.
- It uses a fresh, disposable PostgreSQL service and temporary object storage.
- The source host allowlist contains only \`nafdac.gov.ng\`; redirects are rejected by the existing fetcher.
- ClamAV must be reachable and return CLEAN before artifact storage proceeds.
- The exact source, document, endpoint, and official URL are checked against the controlled seed.
- The workflow does not create provisions, accept candidate interpretations, publish requirements, or determine the guideline's current legal status.
- Human review and any later promotion remain separate governed actions.
- No public mutation API is introduced or enabled.

## Expected result

A successful run prints the endpoint verification result, acquisition event ID, artifact ID and SHA-256, artifact size, extraction run ID, page count, extracted character count, and segment count. Review and requirement promotion are explicitly reported as not started/not performed.

A failed network, redirect, content-type, malware scan, storage, or extraction check fails the workflow. No successful acquisition or extraction should be inferred from registry seeding alone.


## Automated validation

GitHub Actions run [48532653941](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48532653941) passed on commit \`8e0a529ffe1489a9ff4947516009de865782a0cd\`:

- Complete PostgreSQL migration and seed checks: passed.
- Ruff: passed, including this runner and the live ClamAV integration test.
- Mypy: passed, 32 source files.
- Pytest: **456 passed, 1 skipped, 31 warnings**.
- Live ClamAV integration: clean content accepted and EICAR test signature detected.

This CI run validates the runner's static checks and the malware-scanning adapter against a real ClamAV daemon. It does **not** execute the manual NAFDAC source workflow. No live NAFDAC endpoint verification, acquisition, artifact storage, or PDF extraction is claimed until that workflow is dispatched and completes successfully.
