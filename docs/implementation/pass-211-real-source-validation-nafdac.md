# Pass 211 — Real-source validation: NAFDAC health-certificate guideline

**Validation status:** Source identified and its public document content inspected; application-level acquisition and processing are not yet verified.

## Selected source

- Authority: National Agency for Food and Drug Administration and Control (NAFDAC)
- Registry source ID: `nafdac-food-export-health-certificate`
- Endpoint ID: `nafdac-food-export-health-certificate`
- Document ID: `doc-nafdac-food-health-certificate`
- Title: Guidelines for Issuance of Health Certificate for Exportation of Processed & Semi-Processed Food Commodities
- Document reference: `PID-GDL-013-00`
- Official URL: https://www.nafdac.gov.ng/wp-content/uploads/Files/Resources/Guidelines/PORTINSPECTION_GUIDELINES/Guidelines-for-the-Issuance-of-Health-Certificate-for-Exportation-of-Processed-and-Semi-Processed-Food-Commodities.pdf
- Stated effective date: 1 June 2018
- Stated review date: 31 May 2023
- Length: four pages

## What the published document contains

The official document states, among other things:

1. Processed and semi-processed food commodities should not be exported without obtaining an Export/Health Certificate from NAFDAC.
2. The application should identify the manufacturer/warehouse, products, quantities, pack sizes, batch numbers, manufacturing and expiry dates, destination country, and consignee.
3. Supporting documents include NEPC registration evidence, NXP forms for commercial export, a proforma invoice, packing list, product samples, certificate of analysis, and phytosanitary certificate.
4. The process includes application review, warehouse inspection, sampling and laboratory analysis, followed by issuance of a Health Certificate when the required checks are satisfactory.
5. The stated processing timeline is 21 working days, subject to satisfactory review, inspection and laboratory analysis.
6. The document also says issuance of export approval does not guarantee admission into the destination country.

These are extraction targets, not platform-approved legal conclusions. Each item must be checked against its exact page/section locator and the current legal status of the document.

## Registry and acquisition state

The source, endpoint and document metadata are already present in the Nigerian registry seed. The seed deliberately leaves the endpoint UNVERIFIED and the source DISCOVERED.

A live PDF binary download was attempted from the official URL in this validation session but did not succeed. The official web document could be inspected as parsed PDF content, but that is not equivalent to the platform's own source acquisition: no original binary artifact, acquisition event, checksum, or object-storage record was produced by the application.

Accordingly, this validation does **not** claim that the application has acquired or extracted the real source.

## Required execution sequence

1. Confirm the exact registered URL and authority endpoint; verify it with the platform's bounded HTTPS fetcher. Do not treat web search visibility as endpoint verification.
2. Acquire the original PDF through `RegisteredSourceAcquisitionService` and `IngestRegisteredDocument`; preserve the acquisition event, response hash, artifact hash, MIME type and storage key.
3. Run the registered PDF extraction path. Confirm page count, text, extractor version, extraction run, segment locators and artifact processing state.
4. Generate provision candidates from persisted extraction segments. Inspect candidate text and page locators against the original PDF.
5. A qualified human reviewer must decide which candidates represent provisions and assign controlled provision types. Do not auto-accept candidates or use an invented reviewer identity.
6. Create requirement candidates from accepted provisions. Review product/HS-code/country/market scope, explicit general applicability, dates and structured conditions.
7. Promote only after the required human reviews, evidence linkage and immutable revision/rule-set governance checks. Do not publish the document as current law solely because it was downloaded successfully.
8. Read the final requirement, its evidence and full provenance chain. Record extraction misses, manual corrections, unresolved legal interpretation and any source-version uncertainty.

## Stop conditions

- If the endpoint redirects, returns an error, exceeds size limits, or does not return the exact registered URL, acquisition must fail.
- If extraction is empty, materially incomplete, or has no usable page locators, do not create authoritative provisions.
- If the source's current status or amendment history cannot be established, retain a review warning and do not present its requirements as confirmed current law.
- Do not bypass the six disabled legacy mutation endpoints or the Keycloak gate to perform this validation.

## Current conclusion

The document is a strong candidate for the first real-source exercise and its official text provides concrete expected extraction targets. However, the full verify → acquire → extract → review → promote sequence remains pending because the original PDF has not yet been acquired through the application's own pipeline. The next execution must begin with a successful exact-URL endpoint verification and original-binary acquisition, not with manually copied web text.
