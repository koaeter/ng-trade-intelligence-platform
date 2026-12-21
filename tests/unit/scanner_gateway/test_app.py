import pytest
from fastapi.testclient import TestClient

from packages.application.source.content_validation import ScanResult, ScanStatus


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("SCANNER_GATEWAY_TOKEN", "test-token-that-is-at-least-32-characters-long")
    from scanner_gateway import app as gateway_module

    monkeypatch.setattr(
        gateway_module.scanner,
        "scan",
        lambda _content: ScanResult(ScanStatus.CLEAN),
    )
    return TestClient(gateway_module.app)


def test_gateway_rejects_missing_token(client):
    assert client.post("/v1/scan", content=b"test").status_code == 401


def test_gateway_accepts_authenticated_scan(client):
    response = client.post(
        "/v1/scan",
        content=b"%PDF-1.7",
        headers={"Authorization": "Bearer test-token-that-is-at-least-32-characters-long"},
    )
    assert response.status_code == 200
    assert response.json() == {"status": "CLEAN"}


def test_gateway_rejects_oversized_body(client, monkeypatch):
    from scanner_gateway import app as gateway_module

    monkeypatch.setattr(gateway_module, "MAX_SCAN_BYTES", 3)
    response = client.post(
        "/v1/scan",
        content=b"four",
        headers={"Authorization": "Bearer test-token-that-is-at-least-32-characters-long"},
    )
    assert response.status_code == 413


def test_gateway_rejects_oversized_chunked_body_without_content_length(
    client, monkeypatch
):
    from scanner_gateway import app as gateway_module

    monkeypatch.setattr(gateway_module, "MAX_SCAN_BYTES", 3)
    monkeypatch.setattr(
        gateway_module.scanner,
        "scan",
        lambda _content: pytest.fail("Oversized content must never reach the scanner"),
    )
    response = client.post(
        "/v1/scan",
        content=iter([b"12", b"34"]),
        headers={"Authorization": "Bearer test-token-that-is-at-least-32-characters-long"},
    )

    assert response.status_code == 413


def test_gateway_readiness_returns_200_when_clamd_is_available(client, monkeypatch):
    from scanner_gateway import app as gateway_module

    monkeypatch.setattr(gateway_module.scanner, "ping", lambda: True)
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_gateway_readiness_returns_503_when_clamd_is_unavailable(client, monkeypatch):
    from scanner_gateway import app as gateway_module

    monkeypatch.setattr(gateway_module.scanner, "ping", lambda: False)
    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "scanner_unavailable"}


def test_gateway_keeps_accepted_upload_in_memory(client, monkeypatch):
    from scanner_gateway import app as gateway_module

    observed = {}

    def inspect_buffer(content):
        observed["rolled_to_disk"] = content._rolled
        observed["content"] = content.read()
        return ScanResult(ScanStatus.CLEAN)

    monkeypatch.setattr(gateway_module, "MAX_SCAN_BYTES", 4)
    monkeypatch.setattr(gateway_module.scanner, "scan", inspect_buffer)
    response = client.post(
        "/v1/scan",
        content=b"1234",
        headers={"Authorization": "Bearer test-token-that-is-at-least-32-characters-long"},
    )

    assert response.status_code == 200
    assert observed == {"rolled_to_disk": False, "content": b"1234"}
