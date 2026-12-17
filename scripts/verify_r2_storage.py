"""One-shot, non-destructive Cloudflare R2 read/write/delete verification.

Run inside the Render service shell after R2 environment variables are configured:
    python scripts/verify_r2_storage.py

The script writes a tiny uniquely named object, reads and verifies it, checks
its SHA-256 metadata, and deletes it. It never prints credentials or object data.
"""

from __future__ import annotations

import hashlib
import json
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
            )
        )
        return 0
    finally:
        if created:
            storage.delete(key)


if __name__ == "__main__":
    raise SystemExit(main())
