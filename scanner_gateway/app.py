"""Authenticated gateway relaying scans to a private clamd daemon."""

from __future__ import annotations

import asyncio
import hmac
import os
import tempfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from infrastructure.security.clamav import ClamAVScanner
from packages.application.source.content_validation import ScanStatus

MAX_SCAN_BYTES = int(os.getenv("SCANNER_MAX_SCAN_BYTES", str(25 * 1024 * 1024)))
MAX_CONCURRENT_SCANS = int(os.getenv("SCANNER_MAX_CONCURRENT_SCANS", "2"))
TOKEN = os.getenv("SCANNER_GATEWAY_TOKEN", "")
if len(TOKEN) < 32:
    raise RuntimeError("SCANNER_GATEWAY_TOKEN must contain at least 32 characters")
if MAX_SCAN_BYTES <= 0:
    raise RuntimeError("SCANNER_MAX_SCAN_BYTES must be positive")
if MAX_CONCURRENT_SCANS <= 0:
    raise RuntimeError("SCANNER_MAX_CONCURRENT_SCANS must be positive")

SCAN_SEMAPHORE = asyncio.Semaphore(MAX_CONCURRENT_SCANS)

scanner = ClamAVScanner(
    os.getenv("TRADE_CLAMAV_HOST", "clamav"),
    int(os.getenv("TRADE_CLAMAV_PORT", "3310")),
    float(os.getenv("TRADE_CLAMAV_TIMEOUT_SECONDS", "30")),
    MAX_SCAN_BYTES,
)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    yield


app = FastAPI(
    title="Private ClamAV Scanner Gateway",
    docs_url=None,
    redoc_url=None,
    lifespan=lifespan,
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
async def ready() -> JSONResponse:
    """Report ready only when the private ClamAV daemon answers PING."""
    available = await run_in_threadpool(scanner.ping)
    status_code = 200 if available else 503
    return JSONResponse(
        {"status": "ready" if available else "scanner_unavailable"},
        status_code=status_code,
    )


@app.post("/v1/scan")
async def scan(request: Request) -> JSONResponse:
    supplied = request.headers.get("authorization", "")
    if not hmac.compare_digest(supplied.encode(), f"Bearer {TOKEN}".encode()):
        raise HTTPException(status_code=401, detail="Unauthorized")

    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > MAX_SCAN_BYTES:
                raise HTTPException(status_code=413, detail="Content exceeds scan limit")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid content length") from exc

    # Bound concurrent in-memory buffers and never spill uploaded content to disk.
    async with SCAN_SEMAPHORE:
        with tempfile.SpooledTemporaryFile(
            max_size=MAX_SCAN_BYTES, mode="w+b"
        ) as content:
            size = 0
            async for chunk in request.stream():
                size += len(chunk)
                if size > MAX_SCAN_BYTES:
                    raise HTTPException(status_code=413, detail="Content exceeds scan limit")
                content.write(chunk)
            content.seek(0)
            result = await run_in_threadpool(scanner.scan, content)

    body = {"status": result.status.value}
    if result.status is ScanStatus.UNAVAILABLE:
        return JSONResponse(body, status_code=503)
    if result.status is ScanStatus.ERROR:
        return JSONResponse(body, status_code=502)
    return JSONResponse(body)
