from datetime import datetime, timezone

import pytest

from packages.application.source.source_acquisition import (
    AcquiredSourceResponse,
    RegisteredSourceAcquisitionService,
)
from packages.application.source.verify_authority_endpoint import VerifyAuthorityEndpoint
from packages.domain.source.acquisition import AcquisitionEventStatus
from packages.domain.source.authority_endpoint import (
    AuthorityEndpoint,
    EndpointVerificationStatus,
)
from packages.domain.source.models import Source


class EndpointRepository:
    def __init__(self, endpoint):
        self.endpoint = endpoint
        self.updated = None

    def get(self, endpoint_id):
        if self.endpoint.id != endpoint_id:
            return None
        return self.updated or self.endpoint

    def update(self, endpoint):
        self.updated = endpoint


class SourceRepository:
    def __init__(self, source):
        self.source = source

    def get(self, source_id):
        return self.source if self.source.id == source_id else None


class EventRepository:
    def __init__(self):
        self.events = {}

    def add(self, event):
        self.events[event.id] = event

    def get(self, event_id):
        return self.events.get(event_id)

    def link_artifact(self, event_id, artifact_id):
        raise NotImplementedError


class Fetcher:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def fetch(self, url):
        self.calls.append(url)
        return self.response


def endpoint(status=EndpointVerificationStatus.UNVERIFIED, active=True):
    return AuthorityEndpoint(
        "nepc-documents",
        "nepc",
        "https://nepc.gov.ng/export-documents/",
        "EXPORT_PROCEDURES",
        active=active,
        verification_status=status,
    )


def source():
    return Source(
        "nepc-export-documents",
        "NEPC Export Documents",
        "NEPC",
        "OFFICIAL_PROCEDURE",
        "ng",
        "https://nepc.gov.ng/export-documents/",
        endpoint_id="nepc-documents",
    )


def response(status=200, retrieved_url="https://nepc.gov.ng/export-documents/"):
    return AcquiredSourceResponse(
        "https://nepc.gov.ng/export-documents/",
        "text/html",
        b"Official export procedure",
        status,
        retrieved_url,
    )


def test_endpoint_verification_requires_successful_exact_response():
    repository = EndpointRepository(endpoint())
    fetcher = Fetcher(response())

    verified = VerifyAuthorityEndpoint(repository).execute(
        "nepc-documents", fetcher
    )

    assert verified.verification_status is EndpointVerificationStatus.VERIFIED
    assert verified.last_verified_at is not None
    assert repository.updated == verified
    assert fetcher.calls == [endpoint().url]


@pytest.mark.parametrize(
    ("result", "message"),
    [
        (response(status=404), "non-success HTTP status"),
        (response(status=302), "non-success HTTP status"),
        (
            response(retrieved_url="https://untrusted.example/redirected"),
            "registered URL",
        ),
    ],
)
def test_endpoint_verification_rejects_error_and_redirect_responses(result, message):
    repository = EndpointRepository(endpoint())

    with pytest.raises(ValueError, match=message):
        VerifyAuthorityEndpoint(repository).execute(
            "nepc-documents", Fetcher(result)
        )

    assert repository.updated.verification_status is EndpointVerificationStatus.FAILED
    assert repository.updated.verification_note


def test_registered_acquisition_refuses_unverified_endpoint_without_fetching():
    endpoint_repository = EndpointRepository(endpoint())
    events = EventRepository()
    fetcher = Fetcher(response())
    service = RegisteredSourceAcquisitionService(
        SourceRepository(source()), endpoint_repository, events
    )

    with pytest.raises(ValueError, match="has not been verified"):
        service.acquire("nepc-export-documents", fetcher)

    assert fetcher.calls == []
    assert events.events == {}


def test_registered_acquisition_requires_active_endpoint_and_matching_url():
    inactive_repository = EndpointRepository(
        endpoint(EndpointVerificationStatus.VERIFIED, active=False)
    )
    events = EventRepository()
    fetcher = Fetcher(response())
    inactive_service = RegisteredSourceAcquisitionService(
        SourceRepository(source()), inactive_repository, events
    )

    with pytest.raises(ValueError, match="does not exist or is inactive"):
        inactive_service.acquire("nepc-export-documents", fetcher)

    mismatched = AuthorityEndpoint(
        "nepc-documents",
        "nepc",
        "https://nepc.gov.ng/different-page/",
        "EXPORT_PROCEDURES",
        verification_status=EndpointVerificationStatus.VERIFIED,
    )
    mismatch_service = RegisteredSourceAcquisitionService(
        SourceRepository(source()), EndpointRepository(mismatched), events
    )
    with pytest.raises(ValueError, match="does not match"):
        mismatch_service.acquire("nepc-export-documents", fetcher)

    assert fetcher.calls == []
    assert events.events == {}


def test_registered_acquisition_runs_after_endpoint_verification():
    endpoint_repository = EndpointRepository(
        endpoint(EndpointVerificationStatus.VERIFIED)
    )
    events = EventRepository()
    fetcher = Fetcher(response())
    service = RegisteredSourceAcquisitionService(
        SourceRepository(source()), endpoint_repository, events
    )

    acquired, event_id = service.acquire("nepc-export-documents", fetcher)

    assert acquired == response()
    assert fetcher.calls == [source().official_url]
    assert events.events[event_id].status is AcquisitionEventStatus.SUCCEEDED
    assert events.events[event_id].endpoint_id == "nepc-documents"
