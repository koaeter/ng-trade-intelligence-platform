"""Authenticated HTTPS adapter for a separately hosted ClamAV gateway."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import BinaryIO
from urllib.parse import urlparse

from packages.application.source.content_validation import (
    MalwareScanner,
    ScanResult,
    ScanStatus,
)


class RemoteClamAVScanner(MalwareScanner):
    """Send bounded content to a TLS-protected scanner gateway."""

    def __init__(
        self,
        endpoint: str,
        token: str,
        timeout_seconds: float = 30.0,
        max_scan_bytes: int = 25 * 1024 * 1024,
    ) -> None:
        parsed = urlparse(endpoint)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("ClamAV gateway endpoint must use HTTPS")
        if not token.strip():
            raise ValueError("ClamAV gateway token is required")
        if timeout_seconds <= 0 or max_scan_bytes <= 0:
            raise ValueError("ClamAV limits must be positive")
        self.endpoint = endpoint.rstrip("/") + "/v1/scan"
        self.token = token
        self.timeout_seconds = timeout_seconds
        self.max_scan_bytes = max_scan_bytes

    def scan(self, content: BinaryIO) -> ScanResult:
        try:
            data = content.read(self.max_scan_bytes + 1)
            if len(data) > self.max_scan_bytes:
                return ScanResult(
                    ScanStatus.ERROR, "Content exceeds configured ClamAV scan limit"
                )
            request = urllib.request.Request(
                self.endpoint,
                data=data,
                headers={
                    "Content-Type": "application/octet-stream",
                    "Accept": "application/json",
                },
                method="POST",
            )
            # urllib must not forward bearer credentials across HTTP redirects.
            request.add_unredirected_header("Authorization", f"Bearer {self.token}")
            with urllib.request.urlopen(
                request, timeout=self.timeout_seconds
            ) as response:
                payload = json.loads(response.read(4096).decode("utf-8"))
        except urllib.error.HTTPError as exc:
            status = (
                ScanStatus.UNAVAILABLE
                if exc.code in {401, 403, 408, 429, 503, 504}
                else ScanStatus.ERROR
            )
            return ScanResult(status, f"Scanner gateway HTTP {exc.code}")
        except (urllib.error.URLError, TimeoutError, OSError):
            return ScanResult(ScanStatus.UNAVAILABLE, "Scanner gateway unavailable")
        except (ValueError, json.JSONDecodeError):
            return ScanResult(ScanStatus.ERROR, "Invalid scanner gateway response")

        try:
            status = ScanStatus(payload["status"])
        except (KeyError, ValueError, TypeError):
            return ScanResult(ScanStatus.ERROR, "Invalid scanner gateway status")
        if status is ScanStatus.CLEAN:
            return ScanResult(ScanStatus.CLEAN)
        if status is ScanStatus.INFECTED:
            return ScanResult(ScanStatus.INFECTED, "Malware detected")
        if status is ScanStatus.UNAVAILABLE:
            return ScanResult(ScanStatus.UNAVAILABLE, "Scanner unavailable")
        return ScanResult(ScanStatus.ERROR, "Scanner error")


def configured_remote_clamav_scanner() -> RemoteClamAVScanner | None:
    endpoint = os.getenv("TRADE_CLAMAV_URL", "").strip()
    token = os.getenv("TRADE_CLAMAV_TOKEN", "")
    if not endpoint:
        if token:
            raise RuntimeError(
                "TRADE_CLAMAV_URL is required when TRADE_CLAMAV_TOKEN is set"
            )
        return None
    if not token:
        raise RuntimeError(
            "TRADE_CLAMAV_TOKEN is required when TRADE_CLAMAV_URL is set"
        )
    try:
        timeout = float(os.getenv("TRADE_CLAMAV_TIMEOUT_SECONDS", "30"))
        max_bytes = int(
            os.getenv("TRADE_CLAMAV_MAX_SCAN_BYTES", str(25 * 1024 * 1024))
        )
    except ValueError as exc:
        raise RuntimeError("ClamAV configuration values must be numeric") from exc
    return RemoteClamAVScanner(endpoint, token, timeout, max_bytes)
