from http.client import HTTPResponse
from ipaddress import ip_address
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from packages.application.source.source_acquisition import (
    AcquiredSourceResponse,
    SourceAcquisitionPolicy,
)


class _NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Source acquisition does not follow redirects automatically")


class HTTPSourceFetcher:
    """Bounded HTTPS fetcher requiring an explicit host allowlist."""

    def __init__(self, policy: SourceAcquisitionPolicy) -> None:
        self.policy = policy
        self.opener = build_opener(_NoRedirectHandler())

    def fetch(self, url: str) -> AcquiredSourceResponse:
        parsed = urlparse(url)
        host = (parsed.hostname or "").rstrip(".").lower()
        if parsed.scheme != "https":
            raise ValueError("Source acquisition requires HTTPS")
        allowed_hosts = {item.rstrip(".").lower() for item in self.policy.allowed_hosts}
        if not host or host not in allowed_hosts:
            raise ValueError("Source host is not allowlisted")
        if parsed.username or parsed.password:
            raise ValueError("Source URL must not contain credentials")
        try:
            port = parsed.port
        except ValueError as exc:
            raise ValueError("Source URL has an invalid port") from exc
        if port not in (None, 443):
            raise ValueError("Source acquisition requires the default HTTPS port 443")
        try:
            address = ip_address(host)
        except ValueError:
            address = None
        if address is not None and not address.is_global:
            raise ValueError("Non-public source IP addresses are not allowed")

        request = Request(
            url,
            headers={"User-Agent": self.policy.user_agent, "Accept": "*/*"},
            method="GET",
        )
        try:
            with self.opener.open(request, timeout=self.policy.timeout_seconds) as response:
                body = _read_bounded(response, self.policy.max_response_bytes)
                return AcquiredSourceResponse(
                    url=url,
                    content_type=response.headers.get("Content-Type"),
                    body=body,
                    http_status=getattr(response, "status", None),
                    retrieved_url=response.geturl(),
                )
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("Source acquisition failed") from exc


def _read_bounded(response: HTTPResponse, maximum: int) -> bytes:
    if maximum <= 0:
        raise ValueError("Maximum response size must be positive")
    chunks: list[bytes] = []
    size = 0
    while True:
        chunk = response.read(min(1024 * 1024, maximum - size + 1))
        if not chunk:
            break
        size += len(chunk)
        if size > maximum:
            raise ValueError("Source response exceeds configured maximum")
        chunks.append(chunk)
    return b"".join(chunks)
