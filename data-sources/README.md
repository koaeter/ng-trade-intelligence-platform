# Data Sources

This directory documents external and internal information sources.

## Planned source groups

### Nigeria

- Laws and legislation
- Regulations and subsidiary instruments
- Government gazettes
- Agency requirements
- Standards and procedures
- Official trade/export publications

### International

- WTO
- ITC
- UN Comtrade
- World Bank
- Regional and bilateral trade instruments
- Other authoritative datasets

Each source should eventually have documented:

- Authority
- URL/API endpoint
- Data type
- Update frequency
- Licensing/access conditions
- Ingestion method
- Provenance requirements
- Reliability/validation approach

## First real-source validation target

The first real-source exercise uses the user's uploaded NAFDAC guideline, **“Guidelines for Export of Food Commodities (Processed or Semi-Processed Foods)”**:

- Official PDF: https://nafdac.gov.ng/wp-content/uploads/Files/Resources/Guidelines/FOOD/Guidelines-For-Export-Of-Food-Commodities-Processed-Or-Semi-Processed-Foods_Export-Permit.pdf
- Source ID: `nafdac-food-export-permit-guideline`
- Endpoint ID: `nafdac-food-export-permit-guideline`
- Document ID: `doc-nafdac-food-export-permit-guideline`

It is registered separately from the NAFDAC health-certificate guideline PID-GDL-013-00. The new source remains DISCOVERED and its endpoint UNVERIFIED. The available copy does not state a reliable publication/effective date, and current legal status is unresolved. The official PDF's parsed text has been inspected for extraction targets, but direct binary acquisition failed in the validation environment. No application acquisition, extraction, human review, or promotion is claimed yet. See [Pass 211 validation record](../docs/implementation/pass-211-real-source-validation-nafdac.md).
