"""One-shot, non-destructive Cloudflare R2 read/write/delete verification.

Run inside a service shell:
    python scripts/verify_r2_storage.py

For a shell-less staging deployment, set TRADE_R2_STARTUP_SMOKE_CHECK=1
temporarily. The container runs this check before starting the API and emits a
sanitised result to application logs. In that mode failures do not prevent the
read-only staging UI from starting.
"""

from __future__ import annotations

import hashlib
import json
import os
from io import BytesIO
from uuid import uuid4

from infrastructure.storage.config import configured_object_storage
from infrastructure.storage.s3 import S3ObjectStorage


def main() -> int:
    storage = configured_object_storage()
    if not isinstance(storage, S3ObjectStorage):
        raise RuntimeError("R2 verification requires TRADE_STORAGE_PROVIDER=r2")

    payload = b"ng-trade-intelligence-r2-connectivity-check-v1"
    digest = hashlib.sha256(payload).hexdigest()
    key = f"_healthchecks/r2-smoke/{uuid4().hex}.bin"
    created = False

    try:
        stored = storage.put(key, BytesIO(payload), "application/octet-stream")
        created = True
        if stored.key != key or stored.size_bytes != len(payload):
            raise RuntimeError("R2 upload metadata did not match the submitted object")

        with storage.get(key) as body:
            received = body.read()
        if received != payload:
            raise RuntimeError("R2 read-after-write content mismatch")

        metadata = storage.client.head_object(Bucket=storage.bucket, Key=key)
        if metadata.get("Metadata", {}).get("sha256") != digest:
            raise RuntimeError("R2 object SHA-256 metadata mismatch")
        if metadata.get("ContentLength") != len(payload):
            raise RuntimeError("R2 object ContentLength mismatch")

        storage.delete(key)
        created = False
        print(
            json.dumps(
                {
                    "status": "passed",
                    "provider": "r2",
                    "checks": [
                        "upload",
                        "read_after_write",
                        "sha256_metadata",
                        "content_length",
                        "delete",
                    ],
                },
                sort_keys=True,
            ),
            flush=True,
        )
        return 0
    finally:
        if created:
            storage.delete(key)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        if os.getenv("TRADE_R2_SMOKE_NON_BLOCKING") == "1":
            print(
                json.dumps(
                    {
                        "status": "failed",
                        "provider": "r2",
                        "error_type": type(exc).__name__,
                    },
                    sort_keys=True,
                ),
                flush=True,
            )
            raise SystemExit(0) from None
        raise
