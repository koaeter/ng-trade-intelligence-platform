from packages.application.source.authority_endpoint_seed import INITIAL_NIGERIAN_AUTHORITY_ENDPOINTS
from packages.application.source.regulatory_source_seed import INITIAL_NIGERIAN_REGULATORY_SOURCES


def test_initial_nigerian_sources_are_endpoint_bound():
    assert INITIAL_NIGERIAN_REGULATORY_SOURCES
    assert all(source.endpoint_id for source in INITIAL_NIGERIAN_REGULATORY_SOURCES)

def test_initial_nigerian_sources_match_their_registered_endpoint_urls():
    endpoints = {endpoint.id: endpoint for endpoint in INITIAL_NIGERIAN_AUTHORITY_ENDPOINTS}
    assert all(source.endpoint_id in endpoints for source in INITIAL_NIGERIAN_REGULATORY_SOURCES)
    assert all(
        source.official_url == endpoints[source.endpoint_id].url
        for source in INITIAL_NIGERIAN_REGULATORY_SOURCES
    )


def test_initial_nigerian_sources_have_official_urls():
    assert all(source.official_url and source.official_url.startswith("https://") for source in INITIAL_NIGERIAN_REGULATORY_SOURCES)
