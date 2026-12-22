from io import BytesIO

import pytest

from infrastructure.security.clamav import (
    ClamAVScanner,
    configured_malware_scanner,
)
from infrastructure.security.remote_clamav import RemoteClamAVScanner
from packages.application.source.content_validation import (
    NoOpMalwareScanner,
    ScanStatus,
)


class FakeSocket:
    def __init__(self, response=b"stream: OK\\0"):
        self.response = response
        self.sent = []
        self.timeout = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def settimeout(self, timeout):
        self.timeout = timeout

    def sendall(self, data):
        self.sent.append(data)

    def recv(self, size):
        return self.response


def test_clamav_scanner_uses_nul_terminated_instream_protocol(monkeypatch):
    fake = FakeSocket()
    monkeypatch.setattr(
        "infrastructure.security.clamav.socket.create_connection",
        lambda *args, **kwargs: fake,
    )

    result = ClamAVScanner("clamav", chunk_size=4).scan(BytesIO(b"%PDF-1.7"))

    assert result.status is ScanStatus.CLEAN
    assert fake.sent[0] == b"zINSTREAM\\0"
    assert fake.sent[0].endswith(bytes([0]))
    assert b"%PDF" in fake.sent
    assert fake.sent[-1] == bytes(4)


def test_clamav_scanner_rejects_infected_content(monkeypatch):
    fake = FakeSocket(b"stream: Eicar-Test-Signature FOUND\\0")
    monkeypatch.setattr(
        "infrastructure.security.clamav.socket.create_connection",
        lambda *args, **kwargs: fake,
    )

    result = ClamAVScanner("clamav").scan(BytesIO(b"%PDF-1.7"))

    assert result.status is ScanStatus.INFECTED
    assert "FOUND" in (result.reason or "")


def test_clamav_scanner_fails_closed_on_unavailable_daemon(monkeypatch):
    def unavailable(*_args, **_kwargs):
        raise ConnectionRefusedError("not reachable")

    monkeypatch.setattr(
        "infrastructure.security.clamav.socket.create_connection",
        unavailable,
    )

    result = ClamAVScanner("clamav").scan(BytesIO(b"%PDF-1.7"))

    assert result.status is ScanStatus.UNAVAILABLE


def test_clamav_scanner_maps_daemon_error_to_error_status(monkeypatch):
    fake = FakeSocket(b"stream: INSTREAM size limit exceeded ERROR\\0")
    monkeypatch.setattr(
        "infrastructure.security.clamav.socket.create_connection",
        lambda *args, **kwargs: fake,
    )

    result = ClamAVScanner("clamav").scan(BytesIO(b"%PDF-1.7"))

    assert result.status is ScanStatus.ERROR
    assert "ERROR" in (result.reason or "")


def test_clamav_scanner_maps_socket_timeout_to_unavailable(monkeypatch):
    def timed_out(*_args, **_kwargs):
        raise TimeoutError("scanner timed out")

    monkeypatch.setattr(
        "infrastructure.security.clamav.socket.create_connection",
        timed_out,
    )

    result = ClamAVScanner("clamav").scan(BytesIO(b"%PDF-1.7"))

    assert result.status is ScanStatus.UNAVAILABLE


def test_clamav_scanner_rejects_content_over_scan_limit(monkeypatch):
    fake = FakeSocket()
    monkeypatch.setattr(
        "infrastructure.security.clamav.socket.create_connection",
        lambda *args, **kwargs: fake,
    )

    result = ClamAVScanner("clamav", max_scan_bytes=4).scan(BytesIO(b"12345"))

    assert result.status is ScanStatus.ERROR
    assert "scan limit" in (result.reason or "")


def test_clamav_scanner_rejects_unrecognized_response(monkeypatch):
    fake = FakeSocket(b"unexpected")
    monkeypatch.setattr(
        "infrastructure.security.clamav.socket.create_connection",
        lambda *args, **kwargs: fake,
    )

    result = ClamAVScanner("clamav").scan(BytesIO(b"%PDF-1.7"))

    assert result.status is ScanStatus.ERROR


def test_configured_scanner_is_fail_closed_in_development(monkeypatch):
    monkeypatch.delenv("TRADE_CLAMAV_HOST", raising=False)
    monkeypatch.setenv("APP_ENV", "development")

    assert isinstance(configured_malware_scanner(), NoOpMalwareScanner)


def test_production_requires_configured_clamav(monkeypatch):
    monkeypatch.delenv("TRADE_CLAMAV_HOST", raising=False)
    monkeypatch.setenv("APP_ENV", "production")

    with pytest.raises(RuntimeError, match="TRADE_CLAMAV_HOST"):
        configured_malware_scanner()


def test_configured_scanner_reads_daemon_settings(monkeypatch):
    monkeypatch.setenv("TRADE_CLAMAV_HOST", "clamav.internal")
    monkeypatch.setenv("TRADE_CLAMAV_PORT", "3311")
    monkeypatch.setenv("TRADE_CLAMAV_TIMEOUT_SECONDS", "12")
    monkeypatch.setenv("TRADE_CLAMAV_MAX_SCAN_BYTES", "2048")

    scanner = configured_malware_scanner()

    assert isinstance(scanner, ClamAVScanner)
    assert scanner.host == "clamav.internal"
    assert scanner.port == 3311
    assert scanner.timeout_seconds == 12
    assert scanner.max_scan_bytes == 2048


def test_configured_scanner_prefers_authenticated_remote_gateway(monkeypatch):
    monkeypatch.delenv("TRADE_CLAMAV_HOST", raising=False)
    monkeypatch.setenv("TRADE_CLAMAV_URL", "https://scanner.example")
    monkeypatch.setenv("TRADE_CLAMAV_TOKEN", "a-secure-test-token")
    monkeypatch.setenv("APP_ENV", "staging")

    scanner = configured_malware_scanner()

    assert isinstance(scanner, RemoteClamAVScanner)


def test_clamav_scanner_ping_reports_ready(monkeypatch):
    fake = FakeSocket(b"PONG\\0")
    monkeypatch.setattr(
        "infrastructure.security.clamav.socket.create_connection",
        lambda *args, **kwargs: fake,
    )

    assert ClamAVScanner("clamav").ping() is True
    assert fake.sent == [b"zPING\\0"]


def test_clamav_scanner_ping_reports_unavailable(monkeypatch):
    def unavailable(*_args, **_kwargs):
        raise ConnectionRefusedError("not reachable")

    monkeypatch.setattr(
        "infrastructure.security.clamav.socket.create_connection",
        unavailable,
    )

    assert ClamAVScanner("clamav").ping() is False
