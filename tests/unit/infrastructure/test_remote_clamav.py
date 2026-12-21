import json
from io import BytesIO
from urllib.error import HTTPError, URLError

import pytest

from infrastructure.security.remote_clamav import (
    RemoteClamAVScanner,
    configured_remote_clamav_scanner,
)
from packages.application.source.content_validation import ScanStatus


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self, _size):
        return json.dumps(self.payload).encode()


def test_remote_scanner_sends_bearer_authenticated_https_request(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse({"status": "CLEAN"})

    monkeypatch.setattr(
        "infrastructure.security.remote_clamav.urllib.request.urlopen",
        fake_urlopen,
    )
    result = RemoteClamAVScanner("https://scanner.example", "secret").scan(
        BytesIO(b"%PDF-1.7")
    )
    assert result.status is ScanStatus.CLEAN
    assert captured["request"].full_url == "https://scanner.example/v1/scan"
    assert captured["request"].unredirected_hdrs["Authorization"] == "Bearer secret"
    assert captured["request"].data == b"%PDF-1.7"


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        ("CLEAN", ScanStatus.CLEAN),
        ("INFECTED", ScanStatus.INFECTED),
        ("UNAVAILABLE", ScanStatus.UNAVAILABLE),
        ("ERROR", ScanStatus.ERROR),
    ],
)
def test_remote_scanner_maps_gateway_status(status, expected, monkeypatch):
    monkeypatch.setattr(
        "infrastructure.security.remote_clamav.urllib.request.urlopen",
        lambda *_args, **_kwargs: FakeResponse({"status": status}),
    )
    result = RemoteClamAVScanner("https://scanner.example", "token").scan(
        BytesIO(b"data")
    )
    assert result.status is expected


def test_remote_scanner_requires_https_and_token():
    with pytest.raises(ValueError, match="HTTPS"):
        RemoteClamAVScanner("http://scanner.example", "token")
    with pytest.raises(ValueError, match="token"):
        RemoteClamAVScanner("https://scanner.example", " ")


def test_remote_scanner_rejects_oversized_content_without_network(monkeypatch):
    monkeypatch.setattr(
        "infrastructure.security.remote_clamav.urllib.request.urlopen",
        lambda *_args, **_kwargs: pytest.fail("network must not be called"),
    )
    result = RemoteClamAVScanner(
        "https://scanner.example", "token", max_scan_bytes=3
    ).scan(BytesIO(b"four"))
    assert result.status is ScanStatus.ERROR


def test_remote_scanner_fails_closed_when_gateway_is_unavailable(monkeypatch):
    def unavailable(*_args, **_kwargs):
        raise URLError("offline")

    monkeypatch.setattr(
        "infrastructure.security.remote_clamav.urllib.request.urlopen",
        unavailable,
    )
    result = RemoteClamAVScanner("https://scanner.example", "token").scan(
        BytesIO(b"data")
    )
    assert result.status is ScanStatus.UNAVAILABLE


def test_remote_scanner_maps_http_503_to_unavailable(monkeypatch):
    def unavailable(*_args, **_kwargs):
        raise HTTPError("https://scanner.example/v1/scan", 503, "offline", {}, None)

    monkeypatch.setattr(
        "infrastructure.security.remote_clamav.urllib.request.urlopen",
        unavailable,
    )
    result = RemoteClamAVScanner("https://scanner.example", "token").scan(
        BytesIO(b"data")
    )
    assert result.status is ScanStatus.UNAVAILABLE


def test_remote_scanner_configuration_requires_url_and_token(monkeypatch):
    monkeypatch.setenv("TRADE_CLAMAV_URL", "https://scanner.example")
    monkeypatch.delenv("TRADE_CLAMAV_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="TRADE_CLAMAV_TOKEN"):
        configured_remote_clamav_scanner()
