from packages.domain.source.authority_endpoint import AuthorityEndpoint


# Official endpoints verified against the authorities' current public websites.
# Endpoint registration does not imply that every item reachable at the URL is
# a legally authoritative instrument; individual sources still require
# acquisition, classification, review and publication.
INITIAL_NIGERIAN_AUTHORITY_ENDPOINTS = (
    AuthorityEndpoint("nepc-home", "nepc", "https://nepc.gov.ng/", "OFFICIAL_PORTAL", purpose="Official NEPC portal."),
    AuthorityEndpoint("nepc-documents", "nepc", "https://nepc.gov.ng/get-started/export-documents-procedures/", "EXPORT_PROCEDURES", purpose="Export documents and procedures."),
    AuthorityEndpoint("nepc-eregistration", "nepc", "https://nepc.gov.ng/ereg/exporter", "SERVICE_PORTAL", purpose="Exporter e-registration service."),
    AuthorityEndpoint("ncs-home", "ncs", "https://www.customs.gov.ng/", "OFFICIAL_PORTAL", purpose="Official NCS portal and trade information."),
    AuthorityEndpoint("ncs-export-procedure", "ncs", "https://www.customs.gov.ng/rules-guidelines/export-procedure", "EXPORT_PROCEDURE", purpose="Nigeria Customs Service export procedure."),
    AuthorityEndpoint("son-home", "son", "https://son.gov.ng/", "OFFICIAL_PORTAL", purpose="Official SON portal."),
    AuthorityEndpoint("son-standards", "son", "https://son.gov.ng/standards/", "STANDARDS_CATALOGUE", purpose="Public standards information."),
    AuthorityEndpoint("son-product-certification", "son", "https://son.gov.ng/son-product-certification/", "CERTIFICATION_GUIDANCE", purpose="International product certification guidance."),
    AuthorityEndpoint("nafdac-home", "nafdac", "https://www.nafdac.gov.ng/", "OFFICIAL_PORTAL", purpose="Official NAFDAC portal."),
    AuthorityEndpoint("nafdac-export-e-license", "nafdac", "https://nafdac.gov.ng/wp-content/uploads/Files/Resources/Guidelines/PORTINSPECTION_GUIDELINES/2022_To_2027/Guidelines-for-Issuance-of-Export-E-Licenses-for-NAFDAC-Regulated-Products.pdf", "OFFICIAL_GUIDELINE", purpose="Export e-license guideline for NAFDAC-regulated products."),
    AuthorityEndpoint("nafdac-food-export-health-certificate", "nafdac", "https://www.nafdac.gov.ng/wp-content/uploads/Files/Resources/Guidelines/PORTINSPECTION_GUIDELINES/Guidelines-for-the-Issuance-of-Health-Certificate-for-Exportation-of-Processed-and-Semi-Processed-Food-Commodities.pdf", "OFFICIAL_GUIDELINE", purpose="Health-certificate guideline for processed and semi-processed food exports."),
    AuthorityEndpoint("nafdac-food-export-permit-guideline", "nafdac", "https://nafdac.gov.ng/wp-content/uploads/Files/Resources/Guidelines/FOOD/Guidelines-For-Export-Of-Food-Commodities-Processed-Or-Semi-Processed-Foods_Export-Permit.pdf", "OFFICIAL_GUIDELINE", purpose="NAFDAC guideline for export of processed or semi-processed food commodities; current regulatory status requires review."),
    AuthorityEndpoint("naqs-home", "naqs", "https://www.naqs.gov.ng/", "OFFICIAL_PORTAL", purpose="Official NAQS portal."),
    AuthorityEndpoint("naqs-export-requirements", "naqs", "https://naqs.gov.ng/export-requirements/", "EXPORT_REQUIREMENTS", purpose="Official export requirements."),
    AuthorityEndpoint("naqs-plant-quarantine", "naqs", "https://naqs.gov.ng/plant_quarantine/", "REGULATORY_GUIDANCE", purpose="Plant quarantine guidance."),
    AuthorityEndpoint("ninas-home", "ninas", "https://ninas.ng/", "OFFICIAL_PORTAL", purpose="Official NiNAS portal."),
)
