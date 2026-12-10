import os
from io import BytesIO

import pytest

from infrastructure.security.clamav import ClamAVScanner
from packages.application.source.content_validation import ScanStatus


@pytest.mark.integration
def test_live_clamav_scans_clean_content_and_detects_eicar_signature():
    host = os.getenv("TRADE_CLAMAV_HOST")
    if not host:
        pytest.skip("TRADE_CLAMAV_HOST is not configured")

    scanner = ClamAVScanner(
        host,
        port=int(os.getenv("TRADE_CLAMAV_PORT", "3310")),
        timeout_seconds=float(os.getenv("TRADE_CLAMAV_TIMEOUT_SECONDS", "20")),
    )

    clean = scanner.scan(BytesIO(b"%PDF-1.7\nA clean integration-test document.\n"))
    assert clean.status is ScanStatus.CLEAN, clean

    eicar = (
        b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
    )
    infected = scanner.scan(BytesIO(eicar))
    assert infected.status is ScanStatus.INFECTED, infected
