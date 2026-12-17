"""Environment-backed construction of configured object storage."""

from __future__ import annotations

import os
import re
from pathlib import Path

from infrastructure.storage.local import LocalObjectStorage
from infrastructure.storage.s3 import S3ObjectStorage
from packages.application.source.object_storage import ObjectStorage


def configured_object_storage() -> ObjectStorage:
    """Use local files only in development; require R2 explicitly elsewhere."""
    app_env = os.getenv("APP_ENV", "development").strip().casefold()
    provider = os.getenv("TRADE_STORAGE_PROVIDER", "").strip().casefold()

    if not provider:
        if app_env in {"development", "dev", "test"}:
            provider = "local"
        else:
            raise RuntimeError(
                "TRADE_STORAGE_PROVIDER must be explicitly configured outside development"
            )

    if provider == "local":
        if app_env not in {"development", "dev", "test"}:
            raise RuntimeError("Local object storage is not permitted outside development")
        return LocalObjectStorage(
            Path(os.getenv("TRADE_STORAGE_LOCAL_ROOT", ".data/objects"))
        )

    if provider != "r2":
        raise RuntimeError("TRADE_STORAGE_PROVIDER must be 'local' or 'r2'")

    account_id = os.getenv("TRADE_R2_ACCOUNT_ID", "").strip()
    bucket = os.getenv("TRADE_R2_BUCKET", "").strip()
    access_key_id = os.getenv("TRADE_R2_ACCESS_KEY_ID", "").strip()
    secret_access_key = os.getenv("TRADE_R2_SECRET_ACCESS_KEY", "")

    if not all((account_id, bucket, access_key_id, secret_access_key)):
        raise RuntimeError(
            "R2 requires TRADE_R2_ACCOUNT_ID, TRADE_R2_BUCKET, "
            "TRADE_R2_ACCESS_KEY_ID, and TRADE_R2_SECRET_ACCESS_KEY"
        )
    if not re.fullmatch(r"[0-9a-fA-F]{32}", account_id):
        raise RuntimeError("TRADE_R2_ACCOUNT_ID must be a 32-character hexadecimal ID")

    return S3ObjectStorage(
        bucket=bucket,
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        access_key_id=access_key_id,
        secret_access_key=secret_access_key,
        region_name="auto",
    )
