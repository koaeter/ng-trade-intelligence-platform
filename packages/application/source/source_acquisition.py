from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from typing import Protocol
from uuid import uuid4

from packages.application.source.acquisition_repositories import (
    AcquisitionEventRepository,
)
from packages.application.source.authority_endpoint_repositories import (
    AuthorityEndpointRepository,
)
from packages.application.source.constants import DEFAULT_MAX_SOURCE_RESPONSE_BYTES
from packages.application.source.repositories import SourceRepository
from packages.domain.source.acquisition import (
    AcquisitionEvent,
    AcquisitionEventStatus,
)
from packages.domain.source.authority_endpoint import EndpointVerificationStatus
from packages.domain.source.models import Source


@dataclass(frozen=True)
class SourceAcquisitionPolicy:
    allowed_hosts: frozenset[str]
    max_response_bytes: int = DEFAULT_MAX_SOURCE_RESPONSE_BYTES
    timeout_seconds: float = 20.0
    user_agent: str = "NG-Trade-Intelligence-Platform/1.0"


@dataclass(frozen=True)
class AcquiredSourceResponse:
    url: str
    content_type: str | None
    body: bytes
    http_status: int | None = 200
    retrieved_url: str | None = None


class SourceFetcher(Protocol):
    def fetch(self, url: str) -> AcquiredSourceResponse: ...


class RegisteredSourceAcquisitionService:
    """Acquires only from a source already registered in the source registry."""

    def __init__(
        self,
        sources: SourceRepository,
        endpoints: AuthorityEndpointRepository,
        events: AcquisitionEventRepository,
        max_response_bytes: int = DEFAULT_MAX_SOURCE_RESPONSE_BYTES,
    ) -> None:
        if max_response_bytes <= 0:
            raise ValueError("Maximum source response size must be positive")
        self.sources = sources
        self.endpoints = endpoints
        self.events = events
        self.max_response_bytes = max_response_bytes

    def acquire(
        self,
        source_id: str,
        fetcher: SourceFetcher,
        user_agent: str | None = None,
    ) -> tuple[AcquiredSourceResponse, str]:
        source = self.sources.get(source_id)
        if source is None:
            raise ValueError("Source does not exist")
        if not source.endpoint_id:
            raise ValueError("Source is not linked to an authority endpoint")
        if not source.official_url:
            raise ValueError("Registered source has no acquisition URL")
        endpoint = self.endpoints.get(source.endpoint_id)
        if endpoint is None or not endpoint.active:
            raise ValueError("Registered source authority endpoint does not exist or is inactive")
        if endpoint.verification_status is not EndpointVerificationStatus.VERIFIED:
            raise ValueError("Registered source authority endpoint has not been verified")
        if endpoint.url != source.official_url:
            raise ValueError("Registered source URL does not match its authority endpoint")
        response, event_id = TrackedSourceAcquisitionService(
            self.events, self.max_response_bytes
        ).acquire(
            source=source,
            fetcher=fetcher,
            url=source.official_url,
            user_agent=user_agent,
        )
        if response is None:
            raise ValueError("Successful acquisition returned no response")
        return response, event_id


class TrackedSourceAcquisitionService:
    """Fetches a registered source while persisting an auditable acquisition attempt."""

    def __init__(
        self,
        events: AcquisitionEventRepository,
        max_response_bytes: int = DEFAULT_MAX_SOURCE_RESPONSE_BYTES,
    ) -> None:
        if max_response_bytes <= 0:
            raise ValueError("Maximum source response size must be positive")
        self.events = events
        self.max_response_bytes = max_response_bytes

    def acquire(
        self,
        source: Source,
        fetcher: SourceFetcher,
        url: str | None = None,
        user_agent: str | None = None,
    ) -> tuple[AcquiredSourceResponse | None, str]:
        requested_url = url or source.official_url
        if not requested_url:
            raise ValueError("Source has no acquisition URL")
        if source.official_url and requested_url != source.official_url:
            raise ValueError("Acquisition URL does not match registered source URL")

        event_id = str(uuid4())
        started_at = datetime.now(UTC)
        response: AcquiredSourceResponse | None = None
        try:
            response = fetcher.fetch(requested_url)
            if len(response.body) > self.max_response_bytes:
                raise ValueError("Source response exceeds configured maximum")
            if response.http_status is None or not 200 <= response.http_status < 300:
                raise ValueError(
                    f"Source returned non-success HTTP status: {response.http_status}"
                )
            retrieved_url = response.retrieved_url or response.url
            if retrieved_url != requested_url:
                raise ValueError("Source acquisition did not return the requested URL")

            completed_at = datetime.now(UTC)
            event = AcquisitionEvent(
                id=event_id,
                source_id=source.id,
                endpoint_id=source.endpoint_id,
                requested_url=requested_url,
                retrieved_url=retrieved_url,
                started_at=started_at,
                completed_at=completed_at,
                status=AcquisitionEventStatus.SUCCEEDED,
                http_status=response.http_status,
                content_type=response.content_type,
                content_length=len(response.body),
                response_sha256=sha256(response.body).hexdigest(),
                user_agent=user_agent,
            )
            self.events.add(event)
            return response, event_id
        except Exception as exc:
            completed_at = datetime.now(UTC)
            event = AcquisitionEvent(
                id=event_id,
                source_id=source.id,
                endpoint_id=source.endpoint_id,
                requested_url=requested_url,
                retrieved_url=(
                    (response.retrieved_url or response.url) if response is not None else None
                ),
                started_at=started_at,
                completed_at=completed_at,
                status=AcquisitionEventStatus.FAILED,
                http_status=response.http_status if response is not None else None,
                content_type=response.content_type if response is not None else None,
                content_length=len(response.body) if response is not None else None,
                response_sha256=(
                    sha256(response.body).hexdigest() if response is not None else None
                ),
                user_agent=user_agent,
                error_code=type(exc).__name__,
                error_message=str(exc)[:2000] or "Source acquisition failed",
            )
            self.events.add(event)
            raise
