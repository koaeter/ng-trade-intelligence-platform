"""Fail-closed ClamAV daemon adapter using the clamd INSTREAM protocol."""

from __future__ import annotations

import os
import socket
import struct
from typing import BinaryIO

from infrastructure.security.remote_clamav import configured_remote_clamav_scanner
from packages.application.source.content_validation import (
    MalwareScanner,
    NoOpMalwareScanner,
    ScanResult,
    ScanStatus,
)


class ClamAVScanner(MalwareScanner):
    """Stream content to clamd without writing untrusted content to disk."""

    def __init__(
        self,
        host: str,
        port: int = 3310,
        timeout_seconds: float = 10.0,
        max_scan_bytes: int = 25 * 1024 * 1024,
        chunk_size: int = 1024 * 1024,
    ) -> None:
        if not host.strip():
            raise ValueError("ClamAV host is required")
        if not 1 <= port <= 65535:
            raise ValueError("ClamAV port must be between 1 and 65535")
        if timeout_seconds <= 0 or max_scan_bytes <= 0 or chunk_size <= 0:
            raise ValueError("ClamAV limits must be positive")
        self.host = host.strip()
        self.port = port
        self.timeout_seconds = timeout_seconds
        self.max_scan_bytes = max_scan_bytes
        self.chunk_size = chunk_size

    def ping(self) -> bool:
        """Check daemon readiness using clamd's lightweight PING command."""
        try:
            with socket.create_connection(
                (self.host, self.port), timeout=self.timeout_seconds
            ) as connection:
                connection.settimeout(self.timeout_seconds)
                connection.sendall(b"zPING\\0")
                return connection.recv(32).replace(b"\\0", b"").strip() == b"PONG"
        except (OSError, TimeoutError):
            return False

    def scan(self, content: BinaryIO) -> ScanResult:
        try:
            with socket.create_connection(
                (self.host, self.port), timeout=self.timeout_seconds
            ) as connection:
                connection.settimeout(self.timeout_seconds)
                connection.sendall(b"zINSTREAM\0")
                total = 0
                while True:
                    chunk = content.read(self.chunk_size)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > self.max_scan_bytes:
                        return ScanResult(
                            ScanStatus.ERROR,
                            "Content exceeds configured ClamAV scan limit",
                        )
                    connection.sendall(struct.pack("!I", len(chunk)))
                    connection.sendall(chunk)
                connection.sendall(struct.pack("!I", 0))
                response = (
                    connection.recv(4096)
                    .decode("utf-8", errors="replace")
                    .replace("\x00", "")
                    .strip()
                )
        except (OSError, TimeoutError) as exc:
            return ScanResult(ScanStatus.UNAVAILABLE, type(exc).__name__)
        except Exception as exc:
            return ScanResult(ScanStatus.ERROR, type(exc).__name__)

        if response.endswith(" OK"):
            return ScanResult(ScanStatus.CLEAN)
        if response.endswith(" FOUND"):
            return ScanResult(ScanStatus.INFECTED, response[:1000])
        if response.endswith(" ERROR"):
            return ScanResult(ScanStatus.ERROR, response[:1000])
        return ScanResult(ScanStatus.ERROR, "Unrecognized ClamAV response")


def configured_malware_scanner() -> MalwareScanner:
    """Use ClamAV when configured; otherwise fail closed with a no-op scanner.

    Production startup refuses to proceed without an explicitly configured
    scanner. Development remains fail-closed at artifact validation time.
    """
    remote_scanner = configured_remote_clamav_scanner()
    if remote_scanner is not None:
        return remote_scanner

    host = os.getenv("TRADE_CLAMAV_HOST", "").strip()
    app_env = os.getenv("APP_ENV", "development").strip().casefold()
    if not host:
        if app_env in {"prod", "production"}:
            raise RuntimeError("TRADE_CLAMAV_HOST is required in production")
        return NoOpMalwareScanner()

    try:
        port = int(os.getenv("TRADE_CLAMAV_PORT", "3310"))
        timeout = float(os.getenv("TRADE_CLAMAV_TIMEOUT_SECONDS", "10"))
        max_scan_bytes = int(
            os.getenv("TRADE_CLAMAV_MAX_SCAN_BYTES", str(25 * 1024 * 1024))
        )
    except ValueError as exc:
        raise RuntimeError("ClamAV configuration values must be numeric") from exc

    return ClamAVScanner(
        host=host,
        port=port,
        timeout_seconds=timeout,
        max_scan_bytes=max_scan_bytes,
    )
