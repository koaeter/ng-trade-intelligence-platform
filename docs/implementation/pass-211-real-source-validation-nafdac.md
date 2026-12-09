# Pass 211 — Real-source validation: NAFDAC food export guideline

**Status:** Distinct source, endpoint and document metadata registered in the controlled seed. Live binary acquisition and application extraction remain blocked/unverified; no review or promotion is claimed.

## Selected source

- Authority: National Agency for Food and Drug Administration and Control (NAFDAC)
- Title: *Guidelines for Export of Food Commodities (Processed or Semi-Processed Foods)*
- Official PDF: https://nafdac.gov.ng/wp-content/uploads/Files/Resources/Guidelines/FOOD/Guidelines-For-Export-Of-Food-Commodities-Processed-Or-Semi-Processed-Foods_Export-Permit.pdf
- Source ID: `nafdac-food-export-permit-guideline`
- Authority endpoint ID: `nafdac-food-export-permit-guideline`
- Document ID: `doc-nafdac-food-export-permit-guideline`
- Version/publication/effective dates: not stated in the available copy; deliberately not inferred.
- Current regulatory status: unresolved. NAFDAC's current application-forms/guidelines index lists a related health-certificate guideline as Published, but does not establish that this separately titled uploaded guideline is current. The two documents are registered separately.

## Source identity correction

The earlier Pass 211 record incorrectly selected the separate NAFDAC *Guidelines for the Issuance of Health Certificate for Exportation of Processed and Semi-Processed Food Commodities* (PID-GDL-013-00). That document remains a separate registry item. This pass adds the user's uploaded *Guidelines for Export of Food Commodities* as a new source/document/endpoint rather than overwriting the prior records.

The new records are seeded as:
- Source status: `DISCOVERED`
- Endpoint verification: `UNVERIFIED`
- Document version label: `UNSPECIFIED`

This is intentional. A seed registration is not endpoint verification, acquisition, or a legal-status determination.

## Public-source inspection

The official NAFDAC PDF is publicly indexed and its parsed contents are available from the official URL. The visible document includes:
1. Application for a Health or Export Certificate, with submission three weeks before intended export.
2. Exporter/manufacturer/warehouse details, product quantity/net weight, batch, expiry and manufacturing dates, pack size, consignee name and address.
3. Supporting documents including Export Promotion Council registration, NXP form, proforma invoice, phytosanitary certificate, export order, importing-country quality specifications, agrochemical information and packing list.
4. Agency inspection and sampling for laboratory analysis.
5. Establishment inspection parameters including premises, personnel, equipment/facilities, raw materials, quality systems, water supply and documentation.
6. Health Certificate issuance conditional on satisfactory inspection and laboratory results.

These are source-derived extraction targets only. They are not yet application-generated candidates, approved provisions, or authoritative requirements.

## Application work completed

- Added a distinct authority endpoint for the exact official PDF URL.
- Added a distinct source record linked to that endpoint.
- Added a distinct document record linked to that source.
- Added a regression test ensuring the new records remain distinct from the PID-GDL-013-00 health-certificate guideline and remain unverified/discovered.
- Existing six public mutation endpoints remain disabled pending verified Keycloak authentication and authorization.

## Execution results and limitations

A direct binary download attempt from the official PDF URL failed in this execution environment. The parsed public PDF text could be inspected, but it is not a substitute for the original binary artifact. Consequently, this pass does not claim:
- successful endpoint verification by the platform fetcher;
- a persisted acquisition event, response checksum or immutable source artifact;
- an application extraction run or persisted page-level extraction segments;
- generated provision candidates;
- human review/acceptance;
- requirement promotion or publication.

The current registry seed is metadata-only. The next technical step is to run the existing `RegisteredSourceAcquisitionService` and `IngestRegisteredDocument` against the newly seeded records in a controlled PostgreSQL/object-storage integration environment, then invoke the PDF extraction and candidate-generation services. The environment must be able to fetch the exact URL and persist the artifact. Do not bypass the endpoint verification gate or use the user's uploaded copy to fabricate a successful remote acquisition event.

## Human review boundary

The document contains procedural statements with possible legal and operational implications. A reviewer must verify the exact page/section text, the scope of each obligation, current status, and any later replacement or amendment before accepting provisions or promoting requirements. No reviewer identity or approval is fabricated by this pass.


## Automated validation

The corrected source-registry seed and regression test passed CI run [48299916137](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48299916137). The run verified the complete PostgreSQL migration chain through revision 0044, repeatable seed counts (including the additional NAFDAC source, endpoint and document), canonical revision-aware evaluation, read-only API smoke tests, Ruff, mypy, and the test suite (444 passed, 1 skipped). This confirms registry integration and seed repeatability only; it does not change the real-source acquisition limitations above.
